"""Suggest focused Dart and Android tests from source dependencies. Never run them."""
import argparse
from collections import defaultdict, deque
import json
import os
from pathlib import Path
import posixpath
import re

from sync_v5 import changed_paths

SKIP = {'.ai', '.git', '.gradle', '.dart_tool', '.fvm', 'build', 'node_modules', 'Pods'}
DART_URI = re.compile(r'''(?m)^\s*(?:import|export|part)\s+['"]([^'"]+)['"]''')
PACKAGE = re.compile(r'(?m)^\s*package\s+([\w.]+)')
IMPORT = re.compile(r'(?m)^\s*import\s+(?:static\s+)?([\w.]+(?:\*)?)')
DECL = re.compile(r'\b(?:class|interface|object|enum|record|typealias)\s+(\w+)')
COMMENTS = re.compile(r'//[^\n]*|/\*.*?\*/', re.S)


def kind(path):
    if path.endswith('_test.dart'):
        if path.startswith('test/'):
            return 'dart'
        if path.startswith('integration_test/'):
            return 'integration'
    match = re.search(r'(?:^|/)src/(test|androidTest)[^/]*/(?:java|kotlin)/', path)
    if match and '/src/testFixtures/' not in '/' + path and path.endswith(('.kt', '.java')):
        return 'jvm' if match[1] == 'test' else 'device'


def files(root, dart, android):
    for folder, dirs, names in os.walk(root):
        base = Path(folder)
        dirs[:] = [d for d in dirs if d not in SKIP and not (base / d).is_symlink()
                   and (base / d).resolve().is_relative_to(root)]
        if base == root and not android:
            dirs[:] = [d for d in dirs if d in {'lib', 'test', 'integration_test'}]
        for name in names:
            file = base / name
            path = file.relative_to(root).as_posix()
            if file.is_symlink():
                continue
            if ((dart and path.startswith(('lib/', 'test/', 'integration_test/'))
                 and name.endswith('.dart')) or
                    (android and name.endswith(('.kt', '.java')) and 'src' in file.relative_to(root).parts)):
                yield path, COMMENTS.sub('', file.read_text(encoding='utf-8-sig', errors='replace'))


def graph(root, changed):
    """Return reverse dependencies plus independently runnable candidate entry points."""
    dart = any(p.endswith('.dart') for p in changed)
    native = {p for p in changed if p.endswith(('.java', '.kt'))}
    if not dart and not native:
        return {}, {}
    pubspec = root / 'pubspec.yaml'
    prefix = None
    if dart and pubspec.is_file() and not pubspec.is_symlink():
        match = re.search(r'''(?m)^name:\s*['"]?(\w+)''', pubspec.read_text(encoding='utf-8-sig'))
        if match:
            prefix = 'package:' + match[1] + '/'
    reverse = defaultdict(dict)
    tests, units = {}, {}
    owners = defaultdict(set)
    for path, text in files(root, dart, native):
        test_kind = kind(path)
        if path.endswith('.dart'):
            if test_kind and re.search(r'\bmain\s*\(', text):
                tests[path] = test_kind
            for uri in DART_URI.findall(text):
                if prefix and uri.startswith(prefix):
                    dep = 'lib/' + uri[len(prefix):]
                elif ':' not in uri:
                    dep = posixpath.join(posixpath.dirname(path), uri)
                else:
                    continue
                reverse[posixpath.normpath(dep)][path] = 'import'
            continue
        if test_kind and re.search(r'@(?:[\w.]+\.)?(?:Test|ParameterizedTest|RepeatedTest)\b', text):
            tests[path] = test_kind
        package = PACKAGE.search(text)
        ns = package[1] if package else ''
        units[path] = ns, text
        for name in DECL.findall(text):
            owners[ns, name].add(path)
    # Deleted classes can still be imported by their conventional source names.
    for path in native - units.keys():
        rel = re.search(r'(?:^|/)src/[^/]+/(?:java|kotlin)/(.+)\.(?:kt|java)$', path)
        if rel:
            ns, _, name = rel[1].replace('/', '.').rpartition('.')
            owners[ns, name].add(path)
    for path, (ns, text) in units.items():
        for name in set(re.findall(r'\b[A-Z]\w*', IMPORT.sub('', text))):
            candidates = owners.get((ns, name), ())
            if len(candidates) == 1 and path not in candidates:
                reverse[next(iter(candidates))][path] = 'same_package_symbol'
        for target in IMPORT.findall(text):
            package, _, name = target.rpartition('.')
            for dep in owners.get((package, name), ()):
                reverse[dep][path] = 'import'
    return reverse, tests


def select(root, paths=(), base_ref=None, depth=2, limit=12):
    root = Path(root).resolve()
    if not root.is_dir() or not 1 <= depth <= 5 or not 1 <= limit <= 100:
        raise ValueError('Expected project directory, depth 1..5 and limit 1..100')
    if base_ref and base_ref.startswith('-'):
        raise ValueError('Expected a revision for --base-ref')
    changed = {(root / p).resolve().relative_to(root).as_posix()
               for p in (paths or changed_paths(root, base_ref))}
    reverse, tests = graph(root, changed)
    matches, unmatched = {}, []
    associations = defaultdict(list)
    for source in sorted(changed):
        seen = {source}
        queue = deque([([source], 'changed_test')])
        matched = False
        while queue:
            chain, reason = queue.popleft()
            path = chain[0]
            if path in tests:
                matched = True
                associations[path].append(source)
                if path not in matches or len(matches[path]['chain']) > len(chain):
                    matches[path] = dict(path=path, kind=tests[path], reason=reason, chain=chain)
            if len(chain) <= depth:
                for parent, edge in sorted(reverse.get(path, {}).items()):
                    if parent not in seen:
                        seen.add(parent)
                        queue.append(([parent, *chain], edge if len(chain) == 1 else 'transitive'))
        if not matched:
            unmatched.append(source)
    ranked = sorted(matches.values(), key=lambda t: (len(t['chain']), t['kind'] in {'integration', 'device'}, t['path']))
    for candidate in ranked[:limit]:
        selected = candidate['chain'][-1]
        others = [p for p in associations[candidate['path']] if p != selected]
        candidate.update(matched_sources=[selected, *others[:4]], omitted_sources=max(0, len(others) - 4))
    return dict(scope='explicit' if paths else 'git', changed_count=len(changed),
                tests=ranked[:limit], unmatched=unmatched[:limit],
                omitted_tests=max(0, len(ranked)-limit), omitted_unmatched=max(0, len(unmatched)-limit))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('paths', nargs='*', help='Project-relative files, overriding Git discovery')
    parser.add_argument('--base-ref', help='Include paths changed since this Git revision')
    parser.add_argument('--depth', type=int, default=2)
    parser.add_argument('--limit', type=int, default=12)
    args = parser.parse_intermixed_args()
    try:
        report = select(**vars(args))
    except (ValueError, OSError) as error:
        parser.exit(1, str(error) + '\n')
    print(json.dumps(report, sort_keys=True, separators=(',', ':')))


if __name__ == '__main__':
    main()
