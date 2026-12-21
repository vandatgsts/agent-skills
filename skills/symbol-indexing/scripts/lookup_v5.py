"""Read a bounded V5 view of a V4 route, verifying its owning source before exposing records."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from index_v4 import (
    ARCHITECTURE_SHARD_SCHEMA, ROUTE_META, SYMBOL_MANIFEST_SCHEMA, SYMBOL_SHARD_SCHEMA,
    canonical_source, digest, load_json, resolve_inside,
)


class IndexReadError(ValueError):
    """The requested index view is inconsistent or is being updated."""


def lookup(root, platform, kind, value, *, record=False, excerpt=0, limit=8, offset=0):
    if not 1 <= limit <= 32 or not 0 <= excerpt <= 20 or offset < 0:
        raise ValueError('Use limit 1..32, excerpt 0..20 and offset >= 0.')
    if platform not in {'flutter', 'android', 'ios'} or kind not in ROUTE_META or not value:
        raise ValueError('Invalid platform, selector or empty value.')
    root = Path(root).resolve()
    indexes = root / '.ai/indexes'
    manifest_path = indexes / 'symbols' / f'{platform}_symbols.json'
    journal = indexes / f'.index-v4-transaction-{platform}.json'
    if journal.exists():
        raise IndexReadError('Index transaction in progress. Retry after it finishes.')
    manifest = load_json(manifest_path)
    if manifest.get('schema') != SYMBOL_MANIFEST_SCHEMA or manifest['layout']['route_buckets'] != 256:
        raise IndexReadError('Expected a V4 symbol manifest with deterministic route buckets.')
    cache = {}

    def read(relative, schema):
        key = (relative, schema)
        if key not in cache:
            data = load_json(resolve_inside(root, relative))
            if data.get('schema') != schema or data.get('platform') != manifest['platform']:
                raise IndexReadError(f'Invalid schema or platform: {relative}')
            cache[key] = data
        return cache[key]

    def route(route_kind, key):
        schema, collection = ROUTE_META[route_kind]
        bucket = digest(key, 2)
        relative = f"{manifest['layout'][route_kind + '_routes']}/{bucket}.json"
        if not resolve_inside(root, relative).is_file():
            return None
        data = read(relative, schema)
        if data.get('bucket') != bucket:
            raise IndexReadError(f'Invalid bucket: {relative}')
        field = {'source': 'path', 'symbol': 'symbol_id', 'qualified': 'qualified_name'}[route_kind]
        return next((r for r in data[collection] if r[field] == key), None)

    content = {}

    def target_result(source, target):
        result = {'file': source}
        if target:
            result['symbol_id'] = target['symbol_id']
        source_route = route('source', source)
        if source_route is None:
            return {**result, 'status': 'unknown', 'indexed_hash': None, 'current_hash': None}
        if source not in content:
            path = resolve_inside(root, source)
            try:
                raw = path.read_bytes()
            except FileNotFoundError:
                raw = None
            except OSError as error:
                return {**result, 'status': 'unknown', 'indexed_hash': source_route.get('source_hash'),
                        'current_hash': None, 'reason': type(error).__name__}
            content[source] = (raw, hashlib.sha256(raw).hexdigest() if raw is not None else None)
        raw, current_hash = content[source]
        indexed_hash = source_route.get('source_hash')
        result.update(indexed_hash=indexed_hash, current_hash=current_hash)
        if indexed_hash is None:
            result['status'] = 'unknown'
        elif raw is None:
            result['status'] = 'missing'
        elif current_hash != indexed_hash:
            result['status'] = 'stale'
        else:
            result['status'] = 'current'
        if result['status'] != 'current':
            return result
        if target:
            ref = {'id': target['shard_ref'], 'path': target['shard_path']}
            if ref not in source_route['symbol_shards'] or target['symbol_id'] not in source_route['symbol_ids']:
                raise IndexReadError(f'Symbol route has a different owner: {source}')
            shard = read(ref['path'], SYMBOL_SHARD_SCHEMA)
            if shard['id'] != ref['id'] or shard['source'] != source:
                raise IndexReadError(f'Invalid owning shard: {source}')
            sym = next((s for s in shard['symbols'] if s['symbol_id'] == target['symbol_id']), None)
            expected_name = value if kind == 'qualified' else target['qualified_name']
            if not sym or sym['file'] != source or sym['qualified_name'] != expected_name:
                raise IndexReadError(f'Broken symbol route: {source}')
            start, end = sym['start_line'], sym['end_line']
            lines = raw.decode('utf-8').splitlines()
            valid_range = 1 <= start <= end <= len(lines)
            # A matching token is a navigation hint, not an AST declaration check.
            token = re.escape(sym['name'])
            header = lines[start-1:start-1+min(4,end-start+1)] if valid_range else []
            result['evidence'] = ('range_outside_source' if not valid_range else
                                  'name_seen_near_start' if re.search(rf'(?<!\w){token}(?!\w)', '\n'.join(header))
                                  else 'declaration_unconfirmed')
            result.update(qualified_name=expected_name, start_line=start, end_line=end)
            if excerpt and valid_range:
                result['excerpt'] = [s[:320] for s in lines[start-1:min(end,start-1+excerpt)]]
            if record and valid_range:
                result['record'] = sym
        else:
            result['symbol_count'] = len(source_route['symbol_ids'])
            if record:
                ref = source_route['architecture_shard']
                shard = read(ref['path'], ARCHITECTURE_SHARD_SCHEMA)
                if (shard['id'] != ref['id'] or shard['source'] != source or
                        len(shard['files']) != 1 or shard['files'][0]['path'] != source):
                    raise IndexReadError(f'Invalid architecture owner: {source}')
                result['record'] = shard['files'][0]
            if excerpt:
                result['excerpt'] = [s[:320] for s in raw.decode('utf-8').splitlines()[:excerpt]]
        return result

    if kind == 'source':
        value = canonical_source(root, value)
        targets = [(value, None)]
    else:
        hit = route(kind, value)
        entries = (hit['targets'] if kind == 'qualified' else [hit]) if hit else []
        targets = [(entry['file'], entry) for entry in entries]
    if offset and offset >= len(targets):
        raise ValueError('Offset is past the final target.')
    results = [target_result(source, target) for source, target in targets[offset:offset+limit]]
    if journal.exists() or load_json(manifest_path)['generation'] != manifest['generation']:
        raise IndexReadError('The index changed during lookup. Retry.')
    statuses = {r['status'] for r in results}
    status = next(iter(statuses)) if len(statuses) == 1 else ('mixed' if statuses else 'unknown')
    return {'status': status, 'platform': platform, 'selector': kind, 'value': value,
            'generation': manifest['generation'], 'total_targets': len(targets),
            'offset': offset, 'targets': results}


def render(result, *, compact=False, brief=False, max_bytes=None):
    """Format one verified page. Keep records whole, even at the budget boundary."""
    if max_bytes is not None and max_bytes <= 0:
        raise ValueError('--max-bytes must be positive.')
    if not (brief or compact or max_bytes):
        return json.dumps(result, ensure_ascii=True, indent=2), result['status']
    items = result['targets']
    if brief:
        items = [{k: v for k, v in item.items()
                  if k not in {'indexed_hash', 'current_hash', 'record'}} for item in items]
    page = dict(result)
    for count in range(len(items), -1, -1):
        if items and not count:
            break
        page['targets'] = items[:count]
        statuses = {item['status'] for item in page['targets']}
        page['status'] = (next(iter(statuses)) if len(statuses) == 1
                          else 'mixed' if statuses else 'unknown')
        end = page['offset'] + count
        if max_bytes is not None and end < page['total_targets']:
            page['next_offset'] = end
        text = json.dumps(page, ensure_ascii=True, separators=(',', ':'))
        if max_bytes is None or len(text) <= max_bytes:
            return text, page['status']
    raise ValueError('Page exceeds --max-bytes. Increase it or request fewer fields with --brief.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    parser.add_argument('platform', choices=('flutter','android','ios'))
    choices = parser.add_mutually_exclusive_group(required=True)
    for flag in ('--source', '--qualified-name', '--symbol-id'):
        choices.add_argument(flag)
    detail = parser.add_mutually_exclusive_group()
    detail.add_argument('--brief', action='store_true', help='Compact verified results without hash strings or records.')
    parser.add_argument('--compact', action='store_true', help='Minify JSON while preserving every field.')
    parser.add_argument('--max-bytes', type=int, help='Bound the JSON payload, excluding line ending. Resume with --offset.')
    detail.add_argument('--record', action='store_true', help='Include only the selected verified record.')
    parser.add_argument('--excerpt', type=int, default=0, help='Include 0..20 source lines.')
    parser.add_argument('--limit', type=int, default=8)
    parser.add_argument('--offset', type=int, default=0)
    args = parser.parse_args()
    kind,value = next((k,v) for k,v in [('source',args.source),('qualified',args.qualified_name),
                                        ('symbol',args.symbol_id)] if v is not None)
    try:
        result = lookup(args.root, args.platform, kind, value, record=args.record,
                        excerpt=args.excerpt, limit=args.limit, offset=args.offset)
        text, status = render(result, compact=args.compact, brief=args.brief, max_bytes=args.max_bytes)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f'{error}\n')
    print(text)
    return 0 if status == 'current' else 2


if __name__ == '__main__':
    sys.exit(main())
