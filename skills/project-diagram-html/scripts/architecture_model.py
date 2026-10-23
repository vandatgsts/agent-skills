"""Validate a curated architectural model and resolve its V4 evidence."""
from __future__ import annotations

from collections import defaultdict
import copy
import json
import math
from pathlib import Path, PureWindowsPath, PurePosixPath

from v4_graph import GraphError

KINDS = {"dependency", "call", "observe", "inheritance", "inject", "data", "navigation"}
ROLES = {"ui", "state", "service", "repository", "database", "bridge", "model", "other"}


def number(value, context):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise GraphError(f"{context} must be a finite number")
    return value


def rectangle(item, context, canvas):
    result = {key: number(item.get(key), context + "." + key) for key in ("x", "y", "width", "height")}
    if min(result["x"], result["y"]) < 0 or min(result["width"], result["height"]) <= 0:
        raise GraphError(f"Invalid rectangle: {context}")
    if result["x"] + result["width"] > canvas["width"] or result["y"] + result["height"] > canvas["height"]:
        raise GraphError(f"Rectangle outside canvas: {context}")
    return result


def inside(point, rect):
    return rect["x"] < point[0] < rect["x"] + rect["width"] and rect["y"] < point[1] < rect["y"] + rect["height"]


def on_boundary(point, rect):
    x, y = point
    left, top = rect["x"], rect["y"]
    right, bottom = left + rect["width"], top + rect["height"]
    tolerance = .1
    return ((abs(x-left) < tolerance or abs(x-right) < tolerance) and top-tolerance <= y <= bottom+tolerance
            or (abs(y-top) < tolerance or abs(y-bottom) < tolerance) and left-tolerance <= x <= right+tolerance)


def crosses(a, b, rect):
    left, top = rect["x"], rect["y"]
    right, bottom = left + rect["width"], top + rect["height"]
    if a[0] == b[0]:
        return left < a[0] < right and max(min(a[1], b[1]), top) < min(max(a[1], b[1]), bottom)
    if a[1] == b[1]:
        return top < a[1] < bottom and max(min(a[0], b[0]), left) < min(max(a[0], b[0]), right)
    return True


def resolve_architecture(model: dict, graph: dict, root: Path) -> dict:
    if not isinstance(model, dict) or model.get("schema") != "project-architecture-v1":
        raise GraphError("Expected project-architecture-v1. See references/architecture-model.md.")
    root = root.resolve()
    qualified, files = defaultdict(list), defaultdict(list)
    platforms = {p["id"] for p in graph["project"]["platforms"]}
    for node in graph["nodes"]:
        if node.get("qualified_name"):
            qualified[(node["platform"], node["qualified_name"])].append(node)
        if node["kind"] == "file":
            files[(node["platform"], node["file"])].append(node)

    def records(key, required=True):
        result = model.get(key, [])
        if not isinstance(result, list) or any(not isinstance(v, dict) for v in result) or required and not result:
            raise GraphError(f"architecture.{key} must be an array of objects")
        return result

    def text(item, key, context):
        value = item.get(key)
        if not isinstance(value, str) or not value.strip():
            raise GraphError(f"{context}.{key} must be nonempty text")
        return value

    def refs(item, context):
        entries = item.get("refs")
        if not isinstance(entries, list) or not entries:
            raise GraphError(f"{context} requires source references")
        evidence, stale = [], False
        for ref in entries:
            if not isinstance(ref, dict):
                raise GraphError(f"Invalid reference in {context}")
            platform = ref.get("platform") or (next(iter(platforms)) if len(platforms) == 1 else None)
            if platform == "android" and "android_native" in platforms:
                platform = "android_native"
            if platform not in platforms:
                raise GraphError(f"{context}: unknown evidence platform")
            if ref.get("qualified_name"):
                candidates = qualified.get((platform, ref["qualified_name"]), [])
                if not candidates:
                    raise GraphError(f"{context}: missing qualified name {ref['qualified_name']}")
                for node in candidates:
                    evidence.extend(node["evidence"][:1])
                    stale |= node.get("stale", False)
            elif ref.get("file"):
                value = ref["file"]
                if (not isinstance(value, str) or not value or PureWindowsPath(value).drive
                        or PureWindowsPath(value).root or PurePosixPath(value).is_absolute()):
                    raise GraphError(f"{context}: evidence path must be relative")
                path = (root / value.replace("\\", "/")).resolve()
                if not path.is_relative_to(root) or not path.is_file():
                    raise GraphError(f"{context}: missing or unsafe evidence path {value}")
                relative = path.relative_to(root).as_posix()
                start, end = ref.get("start_line"), ref.get("end_line")
                if end is not None and start is None:
                    raise GraphError(f"{context}: end_line needs start_line")
                if start is not None:
                    end = start if end is None else end
                    if type(start) is not int or type(end) is not int or start < 1 or end < start:
                        raise GraphError(f"{context}: invalid source line range")
                    with path.open("rb") as handle:
                        if end > sum(1 for _ in handle):
                            raise GraphError(f"{context}: source line range exceeds file")
                evidence.append({"path": relative, "start_line": start, "end_line": end})
                stale |= any(n.get("stale") for n in files.get((platform, relative), []))
            else:
                raise GraphError(f"{context}: reference requires qualified_name or file")
        return list({json.dumps(e, sort_keys=True): e for e in evidence}.values()), bool(stale)

    canvas = model.get("canvas", {})
    canvas = {key: number(canvas.get(key), "canvas." + key) for key in ("width", "height")}
    if min(canvas.values()) <= 0:
        raise GraphError("Architecture canvas must have positive dimensions")
    output = {"schema": "project-architecture-view-v1", "title": text(model, "title", "architecture"),
              "subtitle": text(model, "subtitle", "architecture"), "canvas": canvas,
              "project": copy.deepcopy(graph["project"]), "warnings": copy.deepcopy(graph.get("warnings", [])),
              "groups": [], "nodes": [], "edges": []}
    groups, nodes, edge_ids = {}, {}, set()
    for group in records("groups"):
        gid = text(group, "id", "group")
        if gid in groups:
            raise GraphError(f"Duplicate architecture group {gid}")
        compiled = {"id": gid, "label": text(group, "label", gid), **rectangle(group, gid, canvas)}
        groups[gid] = compiled
        output["groups"].append(compiled)
    for node in records("nodes"):
        nid = text(node, "id", "node")
        if nid in nodes:
            raise GraphError(f"Duplicate architecture node {nid}")
        group = groups.get(node.get("group"))
        if not group or node.get("role") not in ROLES:
            raise GraphError(f"Invalid group/role for {nid}")
        rect = rectangle(node, nid, canvas)
        if not (group["x"] <= rect["x"] and group["y"] + 24 <= rect["y"]
                and rect["x"]+rect["width"] <= group["x"]+group["width"]
                and rect["y"]+rect["height"] <= group["y"]+group["height"]):
            raise GraphError(f"Node {nid} must lie inside group {group['id']} with room for its label")
        members = node.get("members", [])
        if not isinstance(members, list) or any(not isinstance(v, str) for v in members):
            raise GraphError(f"Invalid member class names for {nid}")
        compiled = {"id": nid, "label": text(node, "label", nid), "description": text(node, "description", nid),
                    "group": group["id"], "role": node["role"], "members": members, **rect}
        compiled["evidence"], compiled["stale"] = refs(node, nid)
        for other in nodes.values():
            if (max(rect["x"], other["x"]) < min(rect["x"]+rect["width"], other["x"]+other["width"])
                    and max(rect["y"], other["y"]) < min(rect["y"]+rect["height"], other["y"]+other["height"])):
                raise GraphError(f"Overlapping architecture nodes {nid} and {other['id']}")
        nodes[nid] = compiled
        output["nodes"].append(compiled)
    for edge in records("edges", required=False):
        eid = text(edge, "id", "edge")
        if eid in edge_ids or eid in nodes:
            raise GraphError(f"Duplicate architecture edge {eid}")
        edge_ids.add(eid)
        start, end = nodes.get(edge.get("from")), nodes.get(edge.get("to"))
        if not start or not end or edge.get("kind") not in KINDS:
            raise GraphError(f"Invalid architecture edge endpoints/kind: {eid}")
        points = edge.get("points")
        if not isinstance(points, list) or len(points) < 2 or any(not isinstance(p, list) or len(p) != 2 for p in points):
            raise GraphError(f"Edge {eid} requires an explicit orthogonal polyline")
        points = [[number(v, eid + ".point") for v in point] for point in points]
        if not on_boundary(points[0], start) or not on_boundary(points[-1], end):
            raise GraphError(f"Edge {eid} must start/end on its node boundaries")
        for point in points:
            if not (0 <= point[0] <= canvas["width"] and 0 <= point[1] <= canvas["height"]):
                raise GraphError(f"Edge {eid} point lies outside canvas")
        for a, b in zip(points, points[1:]):
            if a[0] != b[0] and a[1] != b[1]:
                raise GraphError(f"Edge {eid} must use orthogonal segments")
            for node in nodes.values():
                if crosses(a, b, node):
                    raise GraphError(f"Edge {eid} crosses node {node['id']} between {a} and {b}")
        compiled = {key: edge[key] for key in ("id", "from", "to", "kind")}
        compiled.update({"label": text(edge, "label", eid), "description": text(edge, "description", eid), "points": points,
                         "label_x": number(edge.get("label_x"), eid + ".label_x"), "label_y": number(edge.get("label_y"), eid + ".label_y")})
        for node in nodes.values():
            if inside([compiled["label_x"], compiled["label_y"]], node):
                raise GraphError(f"Edge {eid} label lies inside node {node['id']}")
        compiled["evidence"], compiled["stale"] = refs(edge, eid)
        output["edges"].append(compiled)
    notes = model.get("notes", [])
    if not isinstance(notes, list) or any(not isinstance(v, str) for v in notes):
        raise GraphError("Architecture notes must be strings")
    output["notes"] = notes
    return output
