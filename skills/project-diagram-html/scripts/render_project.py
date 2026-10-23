#!/usr/bin/env python3
"""Render a curated technical architecture or optional explanation as offline HTML."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

from v4_graph import GraphError, build_graph
from story_model import resolve_story
from architecture_model import resolve_architecture
from ads_model import resolve_ads

SKILL_ROOT = Path(__file__).resolve().parents[1]
TOKEN = "__PROJECT_GRAPH_JSON__"


def validate_graph(graph: dict) -> None:
    if graph.get("schema") != "project-diagram-v1":
        raise GraphError("Unsupported diagram model schema")
    nodes = graph.get("nodes", [])
    ids = [node["id"] for node in nodes]
    known = set(ids)
    if len(known) != len(ids):
        raise GraphError("Duplicate diagram node identifiers")
    by_id = {node["id"]: node for node in nodes}
    for node in nodes:
        if node.get("parent") and node["parent"] not in known:
            raise GraphError(f"Missing parent for node {node['id']}")
        visited = {node["id"]}
        parent = node.get("parent")
        while parent:
            if parent in visited:
                raise GraphError(f"Cyclic hierarchy at {node['id']}")
            visited.add(parent)
            parent = by_id[parent].get("parent")
    edge_ids = set()
    for edge in graph.get("edges", []):
        if edge["from"] not in known or edge["to"] not in known:
            raise GraphError(f"Dangling edge {edge['id']}")
        if edge["id"] in edge_ids:
            raise GraphError(f"Duplicate edge {edge['id']}")
        edge_ids.add(edge["id"])
    for flow in graph.get("flows", []):
        for step in flow.get("steps", []):
            if any(target not in known for target in step.get("symbol_ids", [])):
                raise GraphError(f"Unresolved node reference in flow {flow['id']}")


def embed_graph(template: str, graph: dict) -> str:
    if template.count(TOKEN) != 1:
        raise GraphError("Viewer template must contain exactly one graph placeholder")
    payload = json.dumps(graph, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    # A script element must never contain a literal closing tag from index text.
    payload = (payload.replace("&", "\\u0026").replace("<", "\\u003c")
               .replace(">", "\\u003e").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    return template.replace(TOKEN, payload)


def write_atomic(path: Path, text: str, overwrite: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and not overwrite:
        raise GraphError(f"Output exists: {path}. Choose another path or pass --overwrite.")
    fd, temp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        if overwrite:
            os.replace(temp, path)
        elif os.name == "nt":
            # Windows rename is atomic and refuses an existing destination,
            # including on writable volumes without hard-link support.
            os.rename(temp, path)
        else:
            try:
                os.link(temp, path)
            except FileExistsError as error:
                raise GraphError(f"Output already exists: {path}") from error
            except OSError as error:
                raise GraphError(
                    f"Atomic no-overwrite publication is unavailable for {path}: {error}. "
                    "Choose another output directory, or pass --overwrite if replacement is allowed."
                ) from error
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def render(project_root: Path, output: Path, platform: str = "all", overwrite: bool = False,
           *, story_path: Path | None = None, explorer: bool = False, architecture_path: Path | None = None,
           ads_path: Path | None = None) -> dict:
    root = project_root.resolve(strict=True)
    output = output.resolve()
    if output.suffix.lower() != ".html":
        raise GraphError("Output must have a .html extension")
    if output.is_relative_to(root / ".ai" / "indexes"):
        raise GraphError("Choose an output outside .ai/indexes; diagram generation is read-only")
    receipt_path = output.with_suffix(".receipt.json")
    if not overwrite and (output.exists() or receipt_path.exists()):
        raise GraphError(f"Output or receipt already exists: {output}. Choose another path or pass --overwrite.")
    if sum(map(bool, (story_path, explorer, architecture_path))) != 1:
        raise GraphError("Pass --architecture architecture.json for a technical architecture diagram; "
                         "--story story.json for an explanation; or --explorer for a raw symbol browser.")
    if ads_path and not architecture_path:
        raise GraphError('--ads requires --architecture; architecture is the default workspace view')
    graph = build_graph(root, platform=platform)
    validate_graph(graph)
    if architecture_path:
        model = json.loads(Path(architecture_path).read_text(encoding="utf-8-sig"))
        payload = resolve_architecture(model, graph, root)
        template_name = "architecture.html"
    elif story_path:
        story = json.loads(Path(story_path).read_text(encoding="utf-8-sig"))
        payload = resolve_story(story, graph, root)
        template_name = "overview.html"
    else:
        payload = graph
        template_name = "viewer.html"
    template = (SKILL_ROOT / "assets" / template_name).read_text(encoding="utf-8")
    html = embed_graph(template, payload)
    if ads_path:
        ads = resolve_ads(json.loads(Path(ads_path).read_text(encoding='utf-8-sig')), root)
        ads['architectureHtml'] = html
        ads.setdefault('title', graph.get('project', {}).get('name', 'Project'))
        html = embed_graph((SKILL_ROOT / 'assets' / 'workspace.html').read_text(encoding='utf-8'), ads)
    receipt = {
        "schema": "project-diagram-receipt-v1",
        "status": "pass-with-warnings" if graph.get("warnings") else "pass",
        "output": str(output),
        "sha256": hashlib.sha256(html.encode("utf-8")).hexdigest(),
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": graph.get("project"),
        "stats": graph.get("stats"),
        "mode": "architecture-ads" if ads_path else "architecture" if architecture_path else "explorer" if explorer else "overview",
        "warnings": graph.get("warnings", []),
        "checks": {"graph_integrity": "pass", "safe_embedding": "pass",
                   "story_references": "pass" if story_path else "not-applicable",
                   "architecture_geometry_and_references": "pass" if architecture_path else "not-applicable", "semantic_review": "not-automated",
                   "ads_sources_and_keys": "pass" if ads_path else "not-applicable",
                   "full_index_validation": "not-run", "browser": "not-run", "visual_review": "not-run"},
    }
    write_atomic(output, html, overwrite)
    write_atomic(receipt_path, json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", overwrite)
    receipt["receipt"] = str(receipt_path)
    return receipt


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project_root", type=Path)
    parser.add_argument("--output", type=Path, help="Defaults to PROJECT/.ai/diagrams/project-TIMESTAMP/project.html")
    parser.add_argument("--platform", choices=("all", "android", "flutter"), default="all")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument('--ads', type=Path, help='Optional project-ads-v1 model, alongside --architecture')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--architecture", type=Path, help="Curated project-architecture-v1 model with real class names and directed edges")
    mode.add_argument("--story", type=Path, help="Human-authored project-story-v1 explanation, resolved against V4 indexes")
    mode.add_argument("--explorer", action="store_true", help="Technical index browser, only for explicitly requested code exploration")
    args = parser.parse_args()
    output = args.output or args.project_root / ".ai" / "diagrams" / (
        "project-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f")) / "project.html"
    try:
        result = render(args.project_root, output, args.platform, args.overwrite, story_path=args.story, explorer=args.explorer,
                        architecture_path=args.architecture, ads_path=args.ads)
    except (GraphError, OSError, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "fail", "error": str(error)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
