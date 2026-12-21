"""Plan an incremental V5 sync against a project's existing V4 storage."""

import argparse
import fnmatch
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from index_v4 import (
    INDEX_MANIFEST_SCHEMA, SOURCE_ROUTE_SCHEMA, SYMBOL_MANIFEST_SCHEMA, UPDATE_SCHEMA,
    digest, json_text, load_json, resolve_inside, source_hash,
)
from prepare_source_update import baseline_batch
from v5_config import plan_config_updates
from v5_impact import review_impact


def git_paths(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.decode(errors='replace').strip())
    return {os.fsdecode(p) for p in result.stdout.split(b'\0') if p}


def changed_paths(root, base_ref=None):
    # Keep deleted and added sides of a rename. Git diff --relative also
    # supports projects whose root is below the repository root.
    paths = git_paths(root, 'ls-files', '-z', '--modified', '--others', '--exclude-standard', '--', '.')
    paths.update(git_paths(root, 'diff', '--cached', '--relative', '--no-renames', '--name-only', '-z', '--', '.'))
    if base_ref is not None:
        if base_ref.startswith('-'):
            raise ValueError('Expected a Git revision for --base-ref.')
        paths.update(git_paths(root, 'diff', '--relative', '--no-renames', '--name-only', '-z', base_ref, '--', '.'))
    return paths


def manifests(root, platform):
    directory = root / '.ai/indexes'
    if (directory / f'.index-v4-transaction-{platform}.json').exists():
        raise ValueError('A V4 transaction is pending. Recover it with the project wrapper and retry.')
    index_file = directory / f'codeindex_{platform}.json'
    index = load_json(index_file)
    symbol_file = directory / 'symbols' / f'{platform}_symbols.json'
    symbols = load_json(symbol_file)
    if (index['schema'] != INDEX_MANIFEST_SCHEMA or symbols['schema'] != SYMBOL_MANIFEST_SCHEMA
            or resolve_inside(root, index['symbol_manifest']) != symbol_file
            or resolve_inside(root, symbols['index_manifest']) != index_file
            or index['generation'] != symbols['generation'] or index['platform'] != symbols['platform']):
        raise ValueError('Inconsistent V4 manifests. Check the project wrapper and the selected platform.')
    return index, symbols


def indexed_route(root, symbols, path):
    directory = resolve_inside(root, symbols['layout']['source_routes'])
    bucket_file = directory / (digest(path, 2) + '.json')
    if not bucket_file.exists():
        return None
    bucket = load_json(bucket_file)
    if bucket['schema'] != SOURCE_ROUTE_SCHEMA or bucket['platform'] != symbols['platform']:
        raise ValueError(f'Invalid source bucket: {bucket_file}')
    routes = [r for r in bucket['sources'] if r['path'] == path]
    if len(routes) > 1:
        raise ValueError(f'Duplicate source route: {path}')
    return routes[0] if routes else None


def in_scope(path, scope):
    return (any(fnmatch.fnmatch(path, pat) for pat in scope['include'])
            and not any(fnmatch.fnmatch(path, pat) for pat in scope['exclude']))


def project_upsert(root, platform, envelope, wrapper=None):
    wrapper = (root / wrapper).resolve() if wrapper else root / '.ai/tools/index_project.py'
    if wrapper.is_file():
        command = [sys.executable, '-B', str(wrapper), platform]
    elif platform in ('android', 'flutter') and wrapper == root / '.ai/tools/index_project.py':
        folder = 'android-flutter-code-index' if platform == 'flutter' else 'android-kotlin-code-index'
        default = Path(__file__).resolve().parents[2] / folder / 'scripts' / f'index_{platform}_v4.py'
        command = [sys.executable, '-B', str(default), str(root)]
    else:
        raise ValueError(f'Missing project wrapper: {wrapper}')
    with tempfile.TemporaryDirectory(prefix='v5-sync-') as temp:
        data = Path(temp) / 'update.json'
        data.write_text(json_text(envelope), encoding='utf-8')
        result = subprocess.run([*command, 'upsert', '--input', str(data)], cwd=root, capture_output=True)
    if result.returncode:
        raise ValueError((result.stderr or result.stdout).decode(errors='replace').strip())


@baseline_batch()
def sync(root, platform, sources=(), *, base_ref=None, config_literal=False, apply=False, wrapper=None):
    root = root.resolve()
    index, symbols = manifests(root, platform)
    scope = index['index_scope']
    requested = set(sources) or changed_paths(root, base_ref)
    paths = []
    for name in requested:
        if not sources and not in_scope(name, scope):
            continue
        path = (root / name).resolve().relative_to(root).as_posix()
        if in_scope(path, scope):
            paths.append(path)
        elif sources:
            raise ValueError(f'Explicit source is outside {platform} scope: {name}')

    report = {'schema': 'index-sync-report-v5', 'platform': platform, 'generation': index['generation'],
              'changed': [], 'unchanged': [], 'reviews': []}
    existing = []
    routes = {}
    for path in sorted(set(paths)):
        route = indexed_route(root, symbols, path)
        routes[path] = route
        file = root / path
        if not file.is_file():
            if route or sources:
                report['reviews'].append({'path': path, 'reason': 'Removed or missing source. Review callers, named records and deletions.'})
        elif route and route['source_hash'] == source_hash(file):
            report['unchanged'].append(path)
        else:
            existing.append(path)
    empty = {'schema': UPDATE_SCHEMA, 'sources': []}
    if existing:
        envelope, reviews = plan_config_updates(root, platform, existing, base_ref or 'HEAD', config_literal=config_literal)
        report['reviews'].extend(reviews)
    else:
        envelope = empty
    report['changed'] = existing
    updates = envelope.get('sources', [])
    report['source_updates'] = [s['path'] for s in updates]
    report['named_updates'] = {kind: len(envelope.get(kind, [])) for kind in ('features', 'flows', 'bridges')}
    report['summary_update'] = 'summary_markdown' in envelope
    for review in report['reviews']:
        path = review['path']
        review['impact'] = review_impact(root, path, routes.get(path), symbols['platform'], base_ref or 'HEAD')
    if manifests(root, platform)[0]['generation'] != index['generation']:
        raise ValueError('Index changed during planning. Retry sync.')
    if report['reviews']:
        report['status'] = 'review'
        return report
    if not existing:
        report['status'] = 'unchanged'
        return report
    if (envelope.get('schema') != UPDATE_SCHEMA or not set(existing).issubset(report['source_updates'])
            or len(set(report['source_updates'])) != len(updates)):
        raise ValueError('Incomplete or duplicate planned source update.')
    for item in updates:
        if item.get('source_hash') != source_hash(resolve_inside(root, item['path'])):
            raise ValueError(f"Source changed during planning: {item['path']}. Retry sync.")
    report['status'] = 'ready'
    if apply:
        envelope['expected_generation'] = index['generation']
        project_upsert(root, platform, envelope, wrapper)
        after, routes = manifests(root, platform)
        for item in updates:
            path = item['path']
            route = indexed_route(root, routes, path)
            if not route or route['source_hash'] != source_hash(root / path):
                raise ValueError(f'Upsert completed but verification failed for {path}. Check concurrent edits.')
        report.update(status='applied', generation_after=after['generation'])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('platform', choices=('flutter', 'android', 'ios'))
    parser.add_argument('sources', nargs='*', metavar='SOURCE')
    parser.add_argument('--base-ref', help='Include committed changes since this revision and use it as the indexed baseline')
    parser.add_argument('--config-literal', action='store_true', help='Classify verified value-only config edits; exclude routes and channel names')
    parser.add_argument('--apply', action='store_true', help='Upsert only if the entire batch is ready')
    parser.add_argument('--wrapper', type=Path, help='Project wrapper accepting PLATFORM upsert --input FILE')
    args = parser.parse_intermixed_args()
    try:
        report = sync(args.root, args.platform, args.sources, base_ref=args.base_ref,
                      config_literal=args.config_literal, apply=args.apply, wrapper=args.wrapper)
    except (ValueError, OSError, KeyError) as error:
        parser.exit(1, f'{error}\n')
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 2 if report['status'] == 'review' else 0


if __name__ == '__main__':
    sys.exit(main())
