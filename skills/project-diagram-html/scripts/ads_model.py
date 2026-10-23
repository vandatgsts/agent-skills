"""Validate source-backed screen/placement mappings for the optional Ads view."""
from __future__ import annotations

import copy
from pathlib import Path, PureWindowsPath, PurePosixPath

from v4_graph import GraphError


def resolve_ads(model: dict, root: Path) -> dict:
    if not isinstance(model, dict) or model.get('schema') != 'project-ads-v1':
        raise GraphError('Expected project-ads-v1. See references/ads-model.md.')
    root = root.resolve()

    def source_path(value):
        if (not isinstance(value, str) or not value or PureWindowsPath(value).drive
                or PureWindowsPath(value).root or PurePosixPath(value).is_absolute()):
            raise GraphError('Ads source must be a project-relative path')
        path = (root / value.replace('\\', '/')).resolve()
        if not path.is_relative_to(root) or not path.is_file():
            raise GraphError(f'Invalid Ads source: {value}')
        return path

    def text(value, context):
        if not isinstance(value, str) or not value.strip():
            raise GraphError(f'{context} must be nonempty text')
        return value

    result = copy.deepcopy(model)
    variants = result.get('variants')
    if not isinstance(variants, dict) or not variants:
        raise GraphError('Ads variants must be a nonempty object')
    for name, variant in variants.items():
        text(name, 'variant name')
        if not isinstance(variant, dict) or not isinstance(variant.get('enabled'), bool):
            raise GraphError('Each Ads variant requires boolean enabled')
        resources = variant.get('resources')
        if not isinstance(resources, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in resources.items()):
            raise GraphError('Ads variant resources must map keys to strings')
        source_path(variant.get('source'))
    placements = result.get('placements')
    if not isinstance(placements, list) or not placements:
        raise GraphError('Ads placements must be a nonempty array')
    ids, keys = set(), set()
    for placement in placements:
        if not isinstance(placement, dict):
            raise GraphError('Ads placement must be an object')
        for field in ('id', 'key', 'event', 'type', 'condition'):
            text(placement.get(field), 'placement.' + field)
        if placement['id'] in ids:
            raise GraphError('Duplicate Ads placement id: ' + placement['id'])
        ids.add(placement['id'])
        keys.add(placement['key'])
        screens = placement.get('screens') or ([placement['screen']] if placement.get('screen') else None)
        if not isinstance(screens, list) or not screens or any(not isinstance(s, str) or not s.strip() for s in screens):
            raise GraphError('Ads placement requires concrete screens')
        placement['screens'] = list(dict.fromkeys(screens))
        placement['screen'] = placement.get('screen') or screens[0]
        refs = placement.get('sources')
        if not isinstance(refs, list) or not refs:
            raise GraphError('Ads placement requires source references')
        for ref in refs:
            if not isinstance(ref, dict):
                raise GraphError('Invalid Ads source reference')
            path = source_path(ref.get('file'))
            line = ref.get('line')
            if isinstance(line, bool) or not isinstance(line, int) or not 1 <= line <= len(path.read_text(encoding='utf-8-sig').splitlines()):
                raise GraphError(f'Invalid Ads source line: {ref}')
        if any(placement['key'] not in v['resources'] for v in variants.values()):
            raise GraphError('Placement key missing from an Ads variant: ' + placement['key'])
    # App/SDK identifiers are configuration, not necessarily placement keys.
    unused = result.get('unusedKeys', [])
    if not isinstance(unused, list) or any(not isinstance(k, str) or k in keys for k in unused):
        raise GraphError('unusedKeys must list only keys without a mapped placement')
    result['unusedKeys'] = list(dict.fromkeys(unused))
    result.pop('architectureHtml', None)
    return result
