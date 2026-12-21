"""Plan a metadata-only normalization of indexed configuration references."""
import re
from collections import Counter, defaultdict
from pathlib import Path

from index_v4 import QUALIFIED_ROUTE_SCHEMA, UPDATE_SCHEMA, digest, json_text, load_json, resolve_inside
from prepare_source_update import SCALAR_ROW, owned_record, sha
from sync_v5 import in_scope, indexed_route, manifests
from v5_config import AD_UNIT, PROSE_FIELDS, Edit, _rewrite, _summary


def _scoped_paths(root, scope):
    return sorted({p.relative_to(root).as_posix() for pattern in scope['include'] for p in root.glob(pattern)
                   if p.is_file() and in_scope(p.relative_to(root).as_posix(), scope)})


def scope_fingerprint(root, config):
    """Hash the same source set (including unindexed files) used to resolve ownership."""
    platform = config if isinstance(config, str) else config.key
    root = Path(root).resolve()
    scope = manifests(root, platform)[0]['index_scope']
    versions = {name: sha(resolve_inside(root, name).read_bytes()) for name in _scoped_paths(root, scope)}
    return sha(json_text(versions).encode('utf-8'))


def _scope_snapshot(root, scope):
    counts = Counter()
    hits = defaultdict(list)
    versions = {}
    for source in _scoped_paths(root, scope):
        data = resolve_inside(root, source).read_bytes()
        versions[source] = sha(data)
        text = data.decode('utf-8')
        counts.update(re.findall(r'(?=(\d{10}))', text))
        for number, line in enumerate(text.splitlines(), 1):
            for match in AD_UNIT.finditer(line):
                hits[match[0]].append((source, number))
    return counts, hits, versions


def _prose_ids(record, field=''):
    if isinstance(record, dict):
        for key, value in record.items():
            yield from _prose_ids(value, key)
    elif isinstance(record, list):
        for value in record:
            yield from _prose_ids(value, field)
    elif isinstance(record, str) and field in PROSE_FIELDS:
        yield from AD_UNIT.findall(record)


def _rewrite_record(data, edit, source):
    if source != edit.source:
        return _rewrite(data, [edit])
    # An initializer captured in the declaring symbol's signature is canonical
    # declaration data. Rewriting it as prose would also change its symbol ID.
    saved = {}
    symbols = []
    for index, item in enumerate(data['symbols']):
        item = dict(item)
        if item['qualified_name'] == edit.owner and 'signature' in item:
            saved[index] = item.pop('signature')
        symbols.append(item)
    result = _rewrite(dict(data, symbols=symbols), [edit])
    for index, signature in saved.items():
        result['symbols'][index]['signature'] = signature
    return result


def _owner(source, number, lines, symbols, literal):
    if any(marker in line for line in lines for marker in ('/*', '"""', "'''")):
        raise ValueError('Multiline lexical constructs require review.')
    row = SCALAR_ROW.fullmatch(lines[number - 1])
    if not row or row['value'] != literal:
        raise ValueError('Expected a directly assigned configuration literal.')
    candidates = [item for item in symbols if item['start_line'] <= number <= item['end_line']
                  and item['type'] in ('field', 'constant', 'property', 'variable')]
    if len(candidates) != 1:
        raise ValueError('Configuration declaration lacks a unique indexed owner.')
    owner = candidates[0]
    start = owner['start_line']
    declaration = lines[start - 1].strip()
    if not re.search(r'\bconst\b', declaration):
        raise ValueError('Expected a constant declaration.')
    name = re.escape(owner['name'])
    key = ''
    if row['prefix'].rstrip().endswith(':'):
        key = row['prefix'].strip()[:-1]
        if ('.' not in key or not re.search(r'\b' + name + r'\s*=\s*(?:const\s+)?(?:<[^{};()]+>)?\{\s*$', declaration)
                or any(re.search(r'[(){}\[\]]', line.split('//', 1)[0]) for line in lines[start:number - 1])):
            raise ValueError('Map ownership or key requires review.')
        entry = re.compile(r'^\s*' + re.escape(key) + r'\s*:')
        if sum(bool(entry.match(line)) for line in lines[start:owner['end_line']]) != 1:
            raise ValueError('Map key is repeated in this declaration.')
    elif start != number or not re.search(r'\b' + name + r'\b[^=]*=', declaration):
        raise ValueError('Constant ownership requires review.')
    return Edit(source, literal, key, owner['qualified_name'], (literal, literal.rsplit('/', 1)[1]))


def _current_record(root, symbols, source):
    path = resolve_inside(root, source)
    route = indexed_route(root, symbols, source)
    if not route or not path.is_file() or sha(path.read_bytes()) != route['source_hash']:
        raise ValueError(f'Missing or stale source record: {source}')
    return dict(owned_record(root, source, route, symbols['platform']), source_hash=route['source_hash'])


def _unique_target(root, symbols, edit):
    directory = resolve_inside(root, symbols['layout']['qualified_routes'])
    path = directory / (digest(edit.owner, 2) + '.json')
    bucket = load_json(path) if path.exists() else {}
    targets = [target for record in bucket.get('qualified_names', [])
               if record['qualified_name'] == edit.owner for target in record['targets']]
    return (bucket.get('schema') == QUALIFIED_ROUTE_SCHEMA and bucket.get('platform') == symbols['platform']
            and len(targets) == 1 and targets[0]['file'] == edit.source)


def plan_normalization(root, config):
    """Return one generation-guarded upsert envelope and a dry-run report.

    Each source/named record and summary is considered separately. A rejected
    edit to one record cannot overwrite accepted edits to that same record.
    """
    root = Path(root).resolve()
    platform = config if isinstance(config, str) else config.key
    index, symbols = manifests(root, platform)
    generation = index['generation']
    envelope = {'schema': UPDATE_SCHEMA, 'expected_generation': generation, 'sources': []}
    report = {'generation': generation, 'owners': 0, 'replacements': 0, 'reviews': [],
              'source_updates': [], 'named_updates': {}, 'summary_update': False}
    counts, hits, versions = _scope_snapshot(root, index['index_scope'])
    layout = index['layout']
    summary = resolve_inside(root, index['summary_markdown'])
    named = {resolve_inside(root, layout[f'{kind}_shards']): f'{kind}s'
             for kind in ('feature', 'flow', 'bridge')}
    directories = [resolve_inside(root, layout[k]) for k in ('architecture_shards', 'symbol_shards')]
    report['scope_fingerprint'] = sha(json_text(versions).encode('utf-8'))
    # Scan every data shard once. Routes contain derived identifiers, not prose.
    suffixes = {literal.rsplit('/', 1)[1] for literal in hits}
    paths = [summary, *(p for directory in (*directories, *named) for p in directory.rglob('*.json'))]
    raw = {}
    metadata_suffixes = set()
    cache = {}
    edits = []
    def review(path, literal, reason):
        report['reviews'].append({'path': path, 'literal': literal, 'reason': str(reason)})

    for path in sorted(paths):
        text = path.read_text(encoding='utf-8')
        unknown = set(AD_UNIT.findall(text)) - hits.keys()
        if unknown and path != summary:
            unknown.intersection_update(_prose_ids(load_json(path)))
        for literal in sorted(unknown):
            review(path.relative_to(root).as_posix(), literal, 'No full ID in current scoped sources matches this metadata.')
        matches = suffixes.intersection(re.findall(r'(?=(\d{10}))', text))
        if matches:
            raw[path] = text
            metadata_suffixes.update(matches)

    for literal, locations in sorted(hits.items()):
        suffix = literal.rsplit('/', 1)[1]
        if suffix not in metadata_suffixes:
            continue
        source, number = locations[0]
        try:
            if counts[suffix] != 1 or len(locations) != 1:
                raise ValueError('Shared configuration value. Its owner is ambiguous.')
            if source not in cache:
                cache[source] = _current_record(root, symbols, source)
            data = resolve_inside(root, source).read_bytes()
            if sha(data) != versions[source] or sha(data) != cache[source]['source_hash']:
                raise ValueError('Source changed during normalization.')
            edit = _owner(source, number, data.decode('utf-8').splitlines(), cache[source]['symbols'], literal)
            if not _unique_target(root, symbols, edit):
                raise ValueError('The qualified symbol reference is ambiguous.')
            edits.append(edit)
        except ValueError as error:
            review(source, literal, error)
    report['owners'] = len(edits)

    visited = set()
    for path, contents in raw.items():
        source = None
        kind = None
        if path == summary:
            old = contents
        elif path.parent in named:
            kind = named[path.parent]
            old = load_json(path)[kind]
        else:
            source = load_json(path)['source']
            if source in visited:
                continue
            visited.add(source)
            try:
                if source not in cache:
                    cache[source] = _current_record(root, symbols, source)
            except ValueError as error:
                review(source, '', error)
                continue
            old = cache[source]
        new = old
        for edit in edits:
            before = new if path == summary else json_text(new)
            count = before.count(edit.needles[-1])
            if not count:
                continue
            try:
                rewritten = _summary(new, [edit]) if path == summary else _rewrite_record(new, edit, source)
            except ValueError as error:
                review(source or path.relative_to(root).as_posix(), edit.old, error)
                continue
            if rewritten != new:
                new = rewritten
                after = new if path == summary else json_text(new)
                report['replacements'] += count - after.count(edit.needles[-1])
        if new == old:
            continue
        if source is not None:
            envelope['sources'].append(new)
            report['source_updates'].append(source)
        elif kind is not None:
            envelope.setdefault(kind, []).extend(new)
            report['named_updates'][kind] = report['named_updates'].get(kind, 0) + len(new)
        else:
            envelope['summary_markdown'] = new
            report['summary_update'] = True
    if manifests(root, platform)[0]['generation'] != generation:
        raise ValueError('Index changed during normalization. Retry.')
    return envelope, report
