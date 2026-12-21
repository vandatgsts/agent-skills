"""Carry reviewed V4 records across a provably narrow change in source layout."""
from prepare_source_update import git_baseline, sha
from pathlib import Path
import copy
import re


def _plain_comment(line):
    # Keep documentation, directives, TODOs and structured annotations for review.
    return (line.startswith('// ') and
            re.fullmatch(r'[\w\s,.!?-]+', line[3:]) is not None and
            not re.search(r'\b(todo|fixme|ignore|noinspection|coverage|pragma|format|'
                          r'region|endregion|lint|swiftlint|ktlint|language|nolint)\b',
                          line, flags=re.IGNORECASE))


def _other_coordinates(value):
    if isinstance(value, dict):
        return any(key in ('start_line', 'end_line', 'line', 'line_number', 'line_range')
                   or _other_coordinates(item) for key, item in value.items())
    if isinstance(value, list):
        return any(_other_coordinates(item) for item in value)
    return False


def prepare_trivia(root, platform, source, draft, base_ref='HEAD'):
    if platform not in ('flutter', 'android', 'ios') or not draft.get('indexed_hash'):
        return None
    record = draft['source_to_review']
    if record['path'] != source:
        return None
    current = (Path(root) / source).read_bytes()
    if sha(current) != record['source_hash']:
        return None
    previous = git_baseline(root, source, draft['indexed_hash'], base_ref)
    if previous is None:
        return None
    before, after = [b.decode('utf-8').splitlines() for b in (previous, current)]
    # A line may be literal data or a comment body in any of these constructs.
    for lines in (before, after):
        if any(any(token in line for token in ('/*', "'''", '"""', '#/', '\\')) for line in lines):
            return None
    remaining = iter((n, line.strip()) for n, line in enumerate(before, 1) if line.strip())
    old = next(remaining, None)
    positions = {}
    for n, line in enumerate(after, 1):
        line = line.strip()
        if not line:
            continue
        if old and line == old[1]:
            positions[old[0]] = n
            old = next(remaining, None)
        elif not _plain_comment(line):
            return None
    if old is not None or _other_coordinates(record['architecture']):
        return None
    result = copy.deepcopy(record)
    for symbol in result['symbols']:
        for key in ('start_line', 'end_line'):
            original = symbol[key]
            if original not in positions:
                return None
            symbol[key] = positions[original]
        if _other_coordinates({k: v for k, v in symbol.items()
                               if k not in ('start_line', 'end_line')}):
            return None
    return result
