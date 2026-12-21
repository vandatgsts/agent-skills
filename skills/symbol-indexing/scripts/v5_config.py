"""Plan verified source changes and reconcile current metadata in one V4 transaction."""
import fnmatch
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from index_v4 import UPDATE_SCHEMA, digest, load_json, resolve_inside
from prepare_source_update import SCALAR_ROW, git_baseline, prepare, sha
from v5_trivia import prepare_trivia

AD_UNIT = re.compile(r'ca-app-pub-\d{16}/\d{10}')
PROSE_FIELDS = {'summary_markdown', 'description', 'purpose', 'policy', 'waterfall_policy', 'steps'}
PAST = re.compile(r'\b(old|former(?:ly)?|previous(?:ly)?|deprecated|legacy|was|history|historic(?:al)?|example|obsolete|removed)\b', re.I)


@dataclass(frozen=True)
class Edit:
    source: str
    old: str
    key: str
    owner: str
    needles: tuple

    @property
    def reference(self):
        return self.owner if not self.key else f'{self.owner}[{self.key}]'


def _edits(src, before, after, record, opt_in):
    old_lines = before.decode('utf-8').splitlines()
    lines = after.decode('utf-8').splitlines()
    if len(old_lines) != len(lines) or any(t in before.decode('utf-8') for t in ('/*', '"""', "'''")):
        return []
    edits = []
    for n, (old, new) in enumerate(zip(old_lines, lines), 1):
        if old == new:
            continue
        a, b = SCALAR_ROW.fullmatch(old), SCALAR_ROW.fullmatch(new)
        if not a or not b or any(a[g] != b[g] for g in ('prefix', 'end', 'quote')):
            return []
        value, replacement = a['value'], b['value']
        is_ad = bool(AD_UNIT.fullmatch(value) and AD_UNIT.fullmatch(replacement))
        if not (is_ad or opt_in):
            return []
        owners = [s for s in record['symbols'] if s['start_line'] <= n <= s['end_line']
                  and s['type'] in ('field', 'constant', 'property', 'variable')]
        if len(owners) != 1:
            return []
        owner = owners[0]
        decl = lines[owner['start_line'] - 1].strip()
        if not re.search(r'\bconst\b', decl) or not re.search(r'\b' + re.escape(owner['name']) + r'\b', decl):
            return []
        prefix = a['prefix'].strip()
        key = prefix[:-1] if prefix.endswith(':') else ''
        if key:
            plain_map = r'\b' + re.escape(owner['name']) + r'\s*=\s*(?:const\s+)?(?:<[^{};()]+>)?\{\s*$'
            if '.' not in key or not re.search(plain_map, decl):
                return []
            above = lines[owner['start_line']:n - 1]
            if any(re.search(r'[(){}\[\]]', line.split('//', 1)[0]) for line in above):
                return []
        if not key and n != owner['start_line']:
            return []
        # Reject repeated values and value swaps before changing any named record.
        if is_ad:
            needles = (value, value.rsplit('/', 1)[1])
        else:
            old_words = set(re.findall(r'\w+', value))
            new_words = set(re.findall(r'\w+', replacement))
            needles = tuple(dict.fromkeys([value, *sorted(old_words - new_words)]))
        if any(before.decode().count(token) != 1 for token in needles):
            raise ValueError(f'Shared configuration value at {src}:{n}; identify each reference manually.')
        if min(map(len, needles)) < 4:
            raise ValueError(f'Common short value at {src}:{n} requires review.')
        # Some V4 parsers captured the entire map initializer as a signature.
        # Preserve symbol identity unless its declaration string really contains data.
        sig = owner['signature']
        captured_row = key and re.search(re.escape(key) + r"""\s*:\s*['"]([^'"]+)""", sig)
        stale_capture = captured_row and captured_row[1] != value
        if '=' in decl and '=' in sig and (value in sig or stale_capture):
            sig_head = sig.split('=', 1)[0].strip()
            if sig_head != decl.split('=', 1)[0].strip():
                raise ValueError(f'Unverified stored declaration for {owner["qualified_name"]}.')
            owner['signature'] = sig_head
        edits.append(Edit(src, value, key, owner['qualified_name'], needles))
    return edits


def _classify(root, platform, src, base_ref, opt_in):
    draft = prepare(root, platform, src, base_ref)
    if draft['schema'] == UPDATE_SCHEMA:
        return draft['sources'][0], []
    if draft['indexed_hash']:
        before = git_baseline(root, src, draft['indexed_hash'], base_ref)
        if before is not None:
            record = draft['source_to_review']
            after = (root / src).read_bytes()
            if sha(after) != record['source_hash']:
                raise ValueError('Source changed during planning.')
            edits = _edits(src, before, after, record, opt_in)
            if edits:
                return record, edits
            aligned = prepare_trivia(root, platform, src, draft, base_ref)
            if aligned is not None:
                return aligned, []
    raise ValueError(draft['reason'])


def _hit_files(paths, terms):
    paths = [p for p in paths if p.exists()]
    if not paths:
        return []
    if shutil.which('rg'):
        cmd = ['rg', '--no-config', '--no-ignore', '--hidden', '--null', '-l', '-F']
        for term in terms:
            cmd.extend(['-e', term])
        run = subprocess.run([*cmd, '--', *map(str, paths)], capture_output=True)
        if run.returncode not in (0, 1):
            raise ValueError(run.stderr.decode('utf-8', errors='replace'))
        return [Path(p.decode()) for p in run.stdout.split(b'\0') if p]
    needles = [t.encode() for t in terms]
    candidates = (f for p in paths for f in ([p] if p.is_file() else p.rglob('*.json')))
    found = []
    for candidate in candidates:
        raw = candidate.read_bytes()
        if any(t in raw for t in needles):
            found.append(candidate)
    return found


def _check_source_collisions(root, scope, edits):
    literals = [(e.source, needle.encode()) for e in edits for needle in e.needles]
    visited = set()
    for pattern in scope['include']:
        for file in root.glob(pattern):
            if file in visited or not file.is_file():
                continue
            visited.add(file)
            rel = file.relative_to(root).as_posix()
            if any(fnmatch.fnmatch(rel, excl) for excl in scope['exclude']):
                continue
            data = file.read_bytes()
            if any(src != rel and value in data for src, value in literals):
                raise ValueError(f'Configuration value also appears in {rel}; inspect its ownership.')


def _rewrite_text(value, edits, field):
    for edit in edits:
        needles = [n for n in edit.needles if n in value]
        if not needles:
            continue
        if field not in PROSE_FIELDS:
            raise ValueError(f'Value appears in non-prose field {field!r}.')
        label = (edit.key or edit.owner).split('.')[-1]
        pattern = '|'.join(re.escape(n) for n in needles)
        def replace(match):
            prefix = value[:match.start()]
            clause = re.split(r'(?:[.;!?](?:\s|$)|\n)', prefix)[-1]
            suffix = re.split(r'(?:[.;!?](?:\s|$)|\n)', value[match.end():], maxsplit=1)[0]
            # Only current, explicitly labelled slots. E.g. "interSplash uses High 123".
            if (PAST.search(clause + suffix) or not re.search(
                    r'(?<!\w)' + re.escape(label) + r'\b[`\s(:=|]*(?:(?:uses|is|value|android|ios|high|normal)\b[\s:=]*)*$',
                    clause, re.I)):
                raise ValueError(f'Unattributed or historical literal in {field} ({label}); review.')
            return '`' + edit.reference + '`'
        value = re.sub(r'(?<![\w])(?:' + pattern + r')(?![\w])', replace, value)
        if any(n in value for n in needles):
            raise ValueError(f'Literal embedded in another value in {field}; review.')
    return value


def _rewrite(data, edits, field=''):
    if isinstance(data, dict):
        for key in data:
            if any(n in key for e in edits for n in e.needles):
                raise ValueError(f'Identifier field contains old value: {key}')
        result = {}
        for key, value in data.items():
            changed = _rewrite(value, edits, key)
            if changed != value and PAST.search(key.replace('_', ' ')):
                raise ValueError(f'Historical metadata in {key}; review.')
            result[key] = changed
        return result
    if isinstance(data, list):
        return [_rewrite(v, edits, field) for v in data]
    if isinstance(data, str):
        return _rewrite_text(data, edits, field)
    if isinstance(data, (int, float)) and any(str(data) in e.needles for e in edits):
        raise ValueError(f'Numeric literal in {field}; review.')
    return data


def _summary(text, edits):
    lines = []
    headings = {}
    for line in text.splitlines(keepends=True):
        head = re.match(r'^(#{1,6})\s+(.*)', line)
        if head:
            depth = len(head[1])
            headings = {d: title for d, title in headings.items() if d < depth}
            headings[depth] = head[2]
        changed = _rewrite_text(line, edits, 'summary_markdown')
        if changed != line and any(PAST.search(title) for title in headings.values()):
            raise ValueError('Reference is in a historical summary section.')
        lines.append(changed)
    return ''.join(lines)


def _enrich(root, platform, sources, edits, envelope):
    index = load_json(root / '.ai/indexes' / f'codeindex_{platform}.json')
    layout = index['layout']
    kinds = {'flow_shards':'flows','feature_shards':'features','bridge_shards':'bridges'}
    named = {resolve_inside(root, layout[k]): v for k, v in kinds.items()}
    paths = [resolve_inside(root, layout[k]) for k in ('architecture_shards','symbol_shards')]
    summary = resolve_inside(root, index['summary_markdown'])
    terms = {n for e in edits for n in e.needles}
    if sum(len(e.needles) for e in edits) != len(terms):
        raise ValueError('Several changed entries share a literal. Review ownership.')
    _check_source_collisions(root, index['index_scope'], edits)
    for path in sorted(_hit_files([summary, *paths, *named], terms)):
        try:
            if path == summary:
                envelope['summary_markdown'] = _summary(path.read_text(encoding='utf-8'), edits)
            elif path.parent in named:
                kind = named[path.parent]
                records = load_json(path)[kind]
                envelope.setdefault(kind, []).extend(_rewrite(records, edits))
            else:
                source = load_json(path)['source']
                if source not in sources:
                    data = prepare(root, platform, source)
                    if data['schema'] != UPDATE_SCHEMA:
                        raise ValueError(f'Copy belongs to stale source {source}.')
                    extra = data['sources'][0]
                    # Require byte-identical source, including line endings.
                    route_dir = resolve_inside(root,layout['source_routes'])
                    bucket = load_json(route_dir / (digest(source,2)+'.json'))
                    expected = next(r['source_hash'] for r in bucket['sources'] if r['path']==source)
                    if extra['source_hash'] != expected:
                        raise ValueError(f'Copy belongs to stale source {source}.')
                    sources[source] = extra
        except (KeyError, ValueError) as err:
            raise ValueError(f'{path.relative_to(root)}: {err}') from err
    for src in sources:
        try:
            sources[src] = _rewrite(sources[src], edits)
        except ValueError as err:
            raise ValueError(f'{src}: {err}') from err


def plan_config_updates(root, platform, sources, base_ref='HEAD', *, config_literal=False):
    """Return (envelope, reviews). Never expose a partially applicable plan."""
    root = Path(root).resolve()
    records, edits, reviews = {}, [], []
    base = {'schema': UPDATE_SCHEMA, 'sources': []}
    for path in sources:
        try:
            record, changes = _classify(root, platform, path, base_ref, config_literal)
            records[path] = record
            edits.extend(changes)
        except (ValueError, OSError) as err:
            reviews.append({'path':path, 'reason':str(err)})
    if reviews:
        return base, reviews
    envelope = dict(base)
    if edits:
        try:
            _enrich(root, platform, records, edits, envelope)
        except (ValueError, OSError) as err:
            return base, [{'path':edits[0].source, 'reason':str(err)}]
    envelope['sources'] = list(records.values())
    return envelope, []
