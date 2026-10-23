"""Resolve a human-authored project explanation against the V4 evidence snapshot."""
from __future__ import annotations

from collections import defaultdict
import copy
import json
from pathlib import Path, PureWindowsPath, PurePosixPath

from v4_graph import GraphError

ROLES = {"ui", "state", "service", "repository", "database", "bridge", "model", "other"}


def resolve_story(story: dict, graph: dict, project_root: Path) -> dict:
    """Validate structure and references; semantic support remains an author review."""
    if not isinstance(story, dict) or story.get("schema") != "project-story-v1":
        raise GraphError("Expected a project-story-v1 explanation. Read references/reader-story.md.")
    root = project_root.resolve()
    qualified, source_nodes = defaultdict(list), defaultdict(list)
    for node in graph["nodes"]:
        if node.get("qualified_name"):
            qualified[(node["platform"], node["qualified_name"])].append(node)
        if node["kind"] == "file":
            source_nodes[(node["platform"], node["file"])].append(node)
    platforms = {p["id"] for p in graph["project"]["platforms"]}

    def text(record, key, context, optional=False):
        value = record.get(key)
        if optional and value is None:
            return ""
        if not isinstance(value, str) or not value.strip():
            raise GraphError(f"{context}.{key} must be nonempty reader-facing text")
        return value

    def array(record, key, context, required=True):
        value = record.get(key, [])
        if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
            raise GraphError(f"{context}.{key} must be an array of objects")
        if required and not value:
            raise GraphError(f"{context}.{key} cannot be empty")
        return value

    def safe_file(value):
        if (not isinstance(value, str) or not value or PureWindowsPath(value).drive
                or PureWindowsPath(value).root or PurePosixPath(value).is_absolute() or "\x00" in value):
            raise GraphError(f"Invalid story evidence path: {value!r}")
        candidate = (root / value.replace("\\", "/")).resolve()
        if not candidate.is_relative_to(root) or not candidate.is_file():
            raise GraphError(f"Story evidence is missing or outside project: {value}")
        return candidate

    def resolve_refs(record, context):
        evidence, stale = [], False
        for ref in array(record, "refs", context):
            platform = ref.get("platform")
            if platform == "android" and "android_native" in platforms:
                platform = "android_native"
            if not platform and len(platforms) == 1:
                platform = next(iter(platforms))
            if platform not in platforms:
                raise GraphError(f"{context}: unknown or ambiguous evidence platform {platform!r}")
            if ref.get("qualified_name"):
                targets = qualified.get((platform, ref["qualified_name"]), [])
                if not targets:
                    raise GraphError(f"{context}: qualified name not in V4 routes: {ref['qualified_name']}")
                for node in targets:
                    evidence.extend(node["evidence"][:1])
                    stale |= node.get("stale", False)
            elif ref.get("file"):
                full = safe_file(ref["file"])
                relative = full.relative_to(root).as_posix()
                start, end = ref.get("start_line"), ref.get("end_line")
                if end is not None and start is None:
                    raise GraphError(f"{context}: end_line requires start_line")
                if start is not None:
                    end = start if end is None else end
                    if type(start) is not int or type(end) is not int or start < 1 or end < start:
                        raise GraphError(f"{context}: invalid evidence line range")
                    with full.open("rb") as stream:
                        lines = sum(1 for _ in stream)
                    if end > lines:
                        raise GraphError(f"{context}: evidence line range exceeds {relative}")
                evidence.append({"path": relative, "start_line": start, "end_line": end})
                stale |= any(n.get("stale") for n in source_nodes.get((platform, relative), []))
            else:
                raise GraphError(f"{context}: each reference needs qualified_name or file")
        unique = {json.dumps(e, sort_keys=True): e for e in evidence}
        return list(unique.values()), bool(stale)

    output = {"schema": "project-overview-v1", "project": copy.deepcopy(graph["project"]),
              "warnings": copy.deepcopy(graph.get("warnings", []))}
    for key in ("title", "summary", "reader_goal", "scope"):
        output[key] = text(story, key, "story")
    boundaries = story.get("boundaries", [])
    if not isinstance(boundaries, list) or any(not isinstance(v, str) for v in boundaries):
        raise GraphError("story.boundaries must be an array of explanations")
    output["boundaries"] = boundaries

    ids = set()
    output["components"] = []
    for item in array(story, "components", "story"):
        cid = text(item, "id", "component")
        if cid in ids:
            raise GraphError(f"Duplicate reader component: {cid}")
        ids.add(cid)
        role = item.get("role", "other")
        if role not in ROLES:
            raise GraphError(f"Unknown presentation role: {role}")
        component = {key: text(item, key, f"component {cid}") for key in ("title", "description")}
        component.update({"id": cid, "role": role})
        for key in ("why_it_matters", "example"):
            if item.get(key):
                component[key] = text(item, key, f"component {cid}")
        component["evidence"], component["stale"] = resolve_refs(item, f"component {cid}")
        output["components"].append(component)

    def component_ref(record, key, context):
        target = record.get(key)
        if target not in ids:
            raise GraphError(f"{context}: unknown component {target!r}")
        return target

    output["relationships"] = []
    for index, item in enumerate(array(story, "relationships", "story", required=False)):
        context = f"relationship {index + 1}"
        relation = {"from": component_ref(item, "from", context), "to": component_ref(item, "to", context),
                    "label": text(item, "label", context), "description": text(item, "description", context, optional=True)}
        relation["evidence"], relation["stale"] = resolve_refs(item, context)
        output["relationships"].append(relation)

    output["journeys"] = []
    journey_ids = set()
    for item in array(story, "journeys", "story"):
        context = "journey " + text(item, "id", "journey")
        if item["id"] in journey_ids:
            raise GraphError(f"Duplicate {context}")
        journey_ids.add(item["id"])
        journey = {key: text(item, key, context) for key in ("id", "title", "purpose", "outcome")}
        journey["evidence"], journey["stale"] = resolve_refs(item, context)
        journey["steps"] = []
        for index, step in enumerate(array(item, "steps", context)):
            step_context = f"{context} step {index + 1}"
            compiled = {"component": component_ref(step, "component", step_context),
                        "title": text(step, "title", step_context), "description": text(step, "description", step_context)}
            compiled["evidence"], compiled["stale"] = resolve_refs(step, step_context)
            journey["steps"].append(compiled)
        output["journeys"].append(journey)

    output["change_guide"] = []
    for item in array(story, "change_guide", "story"):
        guide = {"question": text(item, "question", "change guide"), "component": component_ref(item, "component", "change guide"),
                 "explanation": text(item, "explanation", "change guide")}
        guide["evidence"], guide["stale"] = resolve_refs(item, "change guide")
        output["change_guide"].append(guide)
    output["supporting"] = []
    for item in array(story, "supporting", "story", required=False):
        support = {key: text(item, key, "supporting") for key in ("title", "description")}
        support["evidence"], support["stale"] = resolve_refs(item, "supporting")
        output["supporting"].append(support)
    return output
