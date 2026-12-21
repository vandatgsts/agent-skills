"""Read-only review hints from a verified source baseline and its owned shards."""
from difflib import SequenceMatcher

from prepare_source_update import git_baseline, owned_record


def caller_hints(symbol):
    names = []
    for field in ('called_by', 'callers'):
        for entry in symbol.get(field, []):
            name = entry
            if isinstance(entry, dict):
                name = entry.get('qualified_name') or entry.get('name')
            if isinstance(name, str) and name and name not in names:
                names.append(name)
                if len(names) == 4:
                    return names
    return names


def hunk_candidates(symbols, old_start, old_end):
    matches = []
    for symbol in symbols:
        start, end = symbol['start_line'], symbol['end_line']
        if old_start == old_end:
            # An insertion is anchored between old_start and old_start + 1.
            # A class enclosing two sibling declarations is ambiguous here.
            if (symbol['type'].lower() not in ('method', 'function', 'constructor', 'getter', 'setter')
                    or not start <= old_start < end):
                continue
        elif start > old_end or end <= old_start:
            continue
        matches.append(symbol)
    local = []
    # Inspect narrow ranges first so a parent can be skipped as soon as a
    # strictly smaller overlapping declaration has been found.
    for symbol in sorted(matches, key=lambda s: (s['end_line'] - s['start_line'], s['start_line'], s['qualified_name'])):
        start, end = symbol['start_line'], symbol['end_line']
        if any(start <= s['start_line'] and s['end_line'] <= end
               and (s['start_line'], s['end_line']) != (start, end) for s in local):
            continue
        local.append(symbol)
        if len(local) == 5:
            break
    return [{'qualified_name': s['qualified_name'], 'caller_hints': caller_hints(s)} for s in local[:4]], len(local) > 4


def review_impact(root, path, route, platform, ref):
    if not route:
        return {'status': 'unknown', 'reason': 'No indexed source baseline.'}
    current = root / path
    if not current.is_file():
        return {'status': 'unknown', 'reason': 'Source is missing in the working tree.'}
    before = git_baseline(root, path, route['source_hash'], ref)
    if before is None:
        return {'status': 'unknown', 'reason': 'No Git blob matches the indexed source hash.'}
    try:
        symbols = owned_record(root, path, route, platform)['symbols']
    except (OSError, ValueError, KeyError) as err:
        return {'status': 'unknown', 'reason': f'Cannot verify owned symbol shards: {err}'}
    # Compare bytes by line so old coordinates correspond to the verified blob.
    matcher = SequenceMatcher(None, before.splitlines(), current.read_bytes().splitlines())
    hunks = []
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == 'equal':
            continue
        if len(hunks) == 8:
            return {'status': 'hints', 'hunks': hunks, 'hunks_truncated': True}
        candidates, truncated = hunk_candidates(symbols, i1, i2)
        hunk = {'operation': op, 'old_lines': [i1 + 1, i2] if i1 != i2 else [],
                'new_lines': [j1 + 1, j2] if j1 != j2 else [], 'symbol_candidates': candidates,
                'candidates_truncated': truncated}
        if op == 'insert':
            hunk['after_old_line'] = i1
        hunks.append(hunk)
    return {'status': 'hints', 'hunks': hunks, 'hunks_truncated': False}
