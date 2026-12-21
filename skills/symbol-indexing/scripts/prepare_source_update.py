"""Prepare one source-owned V4 update. Review drafts intentionally use a different schema."""
import argparse
import hashlib
import json
import re
import subprocess
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path

from index_v4 import (
    ARCHITECTURE_SHARD_SCHEMA, SOURCE_ROUTE_SCHEMA, SYMBOL_MANIFEST_SCHEMA,
    SYMBOL_SHARD_SCHEMA, UPDATE_SCHEMA, digest, json_text, load_json, resolve_inside,
)


# A deliberately narrow mechanical case: one-line configuration rows whose key,
# type, formatting and surrounding code stay identical. Expressions, interpolation,
# string escapes and changes in line count go through semantic review.
SCALAR_ROW = re.compile(
    r"""(?P<prefix>\s*(?:[\w.]+:\s*|(?:static const|const val)\s+[\w:<>? ]+\s*=\s*))"""
    r"""(?P<quote>['"])(?P<value>[a-zA-Z0-9_./:-]+)(?P=quote)(?P<end>[,;]?\s*)"""
)


def sha(data):
    return hashlib.sha256(data).hexdigest()


_batch_blobs = ContextVar('batch_blobs', default=None)


@contextmanager
def baseline_batch():
    """Bound reuse to one planning pass, including any review hints."""
    token = _batch_blobs.set({})
    try:
        yield
    finally:
        _batch_blobs.reset(token)


def git_baseline(root, source, expected, ref):
    cache = _batch_blobs.get()
    key = (root, source, expected, ref)
    if cache is not None and key in cache:
        return cache[key]
    data = _read_git_baseline(root, source, expected, ref)
    if cache is not None and (data is None or len(data) <= 1024 * 1024):
        if len(cache) >= 16:
            del cache[next(iter(cache))]
        cache[key] = data
    return data


def _read_git_baseline(root, source, expected, ref):
    """Only trust a blob whose bytes reproduce the indexed SHA (including CRLF)."""
    for revision in (ref, ''):
        try:
            result = subprocess.run(
                ['git', '-C', str(root), 'cat-file', 'blob', f'{revision}:./{source}'],
                capture_output=True,
            )
        except FileNotFoundError:
            return None
        if result.returncode:
            continue
        blob = result.stdout
        lf = blob.replace(b'\r\n', b'\n')
        for data in (blob, lf, lf.replace(b'\n', b'\r\n')):
            if sha(data) == expected:
                return data
    return None


def review_reason(before, after, record, config_literal):
    old = before.decode('utf-8').splitlines()
    new = after.decode('utf-8').splitlines()
    if old == new:
        return None
    if not config_literal:
        return 'Inspect the edit. Use --config-literal only for a verified configuration value.'
    if len(old) != len(new):
        return 'Line positions changed. Recompute declarations, ranges and semantic links.'
    if any(token in before.decode('utf-8') for token in ('/*', '"""', "'''")):
        return 'File contains multiline lexical constructs. Inspect the changed declaration.'
    metadata = json_text(record)
    for left, right in zip(old, new):
        if left == right:
            continue
        a, b = SCALAR_ROW.fullmatch(left), SCALAR_ROW.fullmatch(right)
        if not a or not b or any(a[g] != b[g] for g in ('prefix', 'quote', 'end')):
            return 'Edit goes beyond a simple quoted configuration value. Review affected symbols.'
        removed = set(re.findall(r'\w+', a['value'])) - set(re.findall(r'\w+', b['value']))
        if a['value'] in metadata or any(t in metadata for t in removed):
            return 'Indexed metadata mentions the old value. Review references before applying.'
    return None


def owned_record(root, source, route, platform):
    def shard(ref, schema):
        data = load_json(resolve_inside(root, ref['path']))
        if (data['id'], data['source'], data['schema'], data['platform']) != (
                ref['id'], source, schema, platform):
            raise ValueError(f"Wrong shard owner or schema: {ref['path']}")
        return data

    files = shard(route['architecture_shard'], ARCHITECTURE_SHARD_SCHEMA)['files']
    if len(files) != 1 or files[0]['path'] != source:
        raise ValueError('Expected one architecture record for the requested source.')
    symbols = []
    for ref in route['symbol_shards']:
        symbols.extend(shard(ref, SYMBOL_SHARD_SCHEMA)['symbols'])
    ids = [s['symbol_id'] for s in symbols]
    if sorted(ids) != sorted(route['symbol_ids']) or len(ids) != len(set(ids)):
        raise ValueError('Owned symbols disagree with the source route.')
    for symbol in symbols:
        if symbol['file'] != source:
            raise ValueError('Symbol claims a different source.')
        symbol.pop('symbol_id')
        symbol.pop('shard_ref', None)
    return {'path': source, 'architecture': files[0], 'symbols': symbols}


def prepare(root, platform, source, ref='HEAD', *, config_literal=False):
    root = root.resolve()
    path = (root / source).resolve()
    source = path.relative_to(root).as_posix()
    after = path.read_bytes()
    after.decode('utf-8')
    source_hash = sha(after)
    indexes = root / '.ai/indexes'
    manifest_path = indexes / 'symbols' / f'{platform}_symbols.json'
    journal = indexes / f'.index-v4-transaction-{platform}.json'
    if journal.exists():
        raise ValueError('A platform transaction is pending. Retry through the project wrapper.')
    manifest = load_json(manifest_path)
    if manifest['schema'] != SYMBOL_MANIFEST_SCHEMA:
        raise ValueError('Expected a V4 symbol manifest.')
    directory = resolve_inside(root, manifest['layout']['source_routes'])
    bucket = directory / (digest(source, 2) + '.json')
    route = None
    if bucket.exists():
        data = load_json(bucket)
        if data['schema'] != SOURCE_ROUTE_SCHEMA or data['platform'] != manifest['platform']:
            raise ValueError('Unexpected source route bucket.')
        found = [r for r in data['sources'] if r['path'] == source]
        if len(found) > 1:
            raise ValueError('Duplicate source route.')
        route = next(iter(found), None)

    record = {'path': source, 'architecture': {'path': source}, 'symbols': []}
    reason = 'New source. Describe its architecture and every current symbol.'
    if route:
        record = owned_record(root, source, route, manifest['platform'])
        before = after if source_hash == route['source_hash'] else git_baseline(
            root, source, route['source_hash'], ref)
        reason = ('Indexed contents could not be verified. Reconcile the whole source.'
                  if before is None else review_reason(before, after, record, config_literal))
    if journal.exists() or load_json(manifest_path)['generation'] != manifest['generation']:
        raise ValueError('Index changed during preparation. Retry.')
    record['source_hash'] = source_hash
    if reason:
        return {'schema': 'code-source-review-v4', 'reason': reason,
                'indexed_hash': route['source_hash'] if route else None,
                'source_to_review': record}
    return {'schema': UPDATE_SCHEMA, 'sources': [record]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('platform', choices=('flutter', 'android', 'ios'))
    parser.add_argument('source')
    parser.add_argument('--base-ref', default='HEAD', help='Git revision containing the indexed source')
    parser.add_argument('--config-literal', action='store_true',
                        help='Confirm a value-only configuration edit, excluding routes, channels and APIs')
    parser.add_argument('--output', required=True, type=Path, help='New JSON file to write')
    args = parser.parse_args()
    try:
        if args.output.resolve().is_relative_to((args.root / '.ai/indexes').resolve()):
            raise ValueError('Choose an output path outside the live index.')
        data = prepare(args.root, args.platform, args.source, args.base_ref,
                       config_literal=args.config_literal)
        with args.output.open('x', encoding='utf-8', newline='\n') as stream:
            stream.write(json_text(data))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'{error}\n')
    if data['schema'] != UPDATE_SCHEMA:
        parser.exit(2, f"Review {args.output}: {data['reason']}\n")
    print(f'Prepared {args.output}. Check affected flow, feature and summary records before upsert.')


if __name__ == '__main__':
    main()
