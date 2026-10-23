#!/usr/bin/env python3
"""Behavioral checks for V4 projection, offline delivery and input boundaries."""
from __future__ import annotations

from collections import defaultdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from render_project import embed_graph, render, validate_graph, write_atomic
from v4_graph import GraphError, build_graph
from story_model import resolve_story
from architecture_model import resolve_architecture
from ads_model import resolve_ads


def write_json(root, relative, value):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def fixture(root, key="android", platform="android_native", symbols=None, flows=None, bridges=None):
    symbols = symbols if symbols is not None else [
        {"symbol_id": "run", "name": "run", "qualified_name": "demo.run", "calls": ["demo.save"], "is_async": True},
        {"symbol_id": "save-1", "name": "save", "qualified_name": "demo.save", "signature": "save(Int)"},
        {"symbol_id": "save-2", "name": "save", "qualified_name": "demo.save", "signature": "save(String)"},
    ]
    flows, bridges = flows or [], bridges or []
    source = "lib/demo.dart" if key == "flutter" else "app/src/main/java/demo/Demo.kt"
    source_path = root / source
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text("// synthetic source\n" * 30, encoding="utf-8")
    base = f".ai/indexes/{key}"
    symbase = f".ai/indexes/symbols/{key}"
    layout = {"strategy": "source-owned-semantic-shards", "route_buckets": 256,
              "architecture_shards": base + "/architecture", "feature_shards": base + "/features",
              "flow_shards": base + "/flows", "bridge_shards": base + "/bridges",
              "symbol_shards": symbase + "/shards", "source_routes": symbase + "/routes/source",
              "symbol_routes": symbase + "/routes/symbol", "qualified_routes": symbase + "/routes/qualified"}
    for name, directory in layout.items():
        if name.endswith("shards") or name.endswith("routes"):
            (root / directory).mkdir(parents=True, exist_ok=True)
    archpath, shardpath = layout["architecture_shards"] + "/demo.json", layout["symbol_shards"] + "/demo.json"
    common = {"platform": platform, "source": source, "module": "app", "feature": "demo"}
    record = {"path": source, "module": "app", "feature": "demo", "layer": "presentation", "purpose": "Fixture"}
    write_json(root, archpath, {"schema": "code-architecture-shard-v4", "id": "arch", **common, "files": [record]})
    records = [{"type": "method", "signature": "run()", "file": source, "platform": platform,
                "shard_ref": "shard", "start_line": 2, "end_line": 5, **s} for s in symbols]
    write_json(root, shardpath, {"schema": "code-symbol-shard-v4", "id": "shard", **common, "symbols": records})
    route = {"path": source, "source_hash": hashlib.sha256(source_path.read_bytes()).hexdigest(),
             "architecture_shard": {"id": "arch", "path": archpath},
             "symbol_shards": [{"id": "shard", "path": shardpath}], "symbol_ids": [s["symbol_id"] for s in records]}
    write_json(root, layout["source_routes"] + "/00.json", {"schema": "code-source-route-shard-v4", "platform": platform, "sources": [route]})
    targets = [{"symbol_id": s["symbol_id"], "qualified_name": s["qualified_name"], "file": source,
                "shard_ref": "shard", "shard_path": shardpath} for s in records]
    write_json(root, layout["symbol_routes"] + "/00.json", {"schema": "code-symbol-route-shard-v4", "platform": platform, "symbols": targets})
    qualified = defaultdict(list)
    for target in targets:
        qualified[target["qualified_name"]].append({k: v for k, v in target.items() if k != "qualified_name"})
    write_json(root, layout["qualified_routes"] + "/00.json", {"schema": "code-qualified-route-shard-v4", "platform": platform,
               "qualified_names": [{"qualified_name": q, "targets": ts} for q, ts in qualified.items()]})
    for name, values in (("flow", flows), ("bridge", bridges)):
        if values:
            write_json(root, layout[f"{name}_shards"] + "/demo.json", {"schema": f"code-{name}-shard-v4", "platform": platform, name + "s": values})
    stats = {"source_count": 1, "symbol_count": len(records), "feature_count": 0,
             "flow_count": len(flows), "bridge_count": len(bridges)}
    ap, sp = f".ai/indexes/codeindex_{key}.json", f".ai/indexes/symbols/{key}_symbols.json"
    common_manifest = {"version": 4, "platform": platform, "generation": 7, "project_name": "Demo", "layout": layout, "stats": stats}
    write_json(root, ap, {"schema": "code-index-manifest-v4", **common_manifest, "symbol_manifest": sp})
    write_json(root, sp, {"schema": "code-symbol-manifest-v4", **common_manifest, "index_manifest": ap})
    return {"source": source, "arch": archpath, "shard": shardpath, "manifest": ap, "routes": layout["source_routes"] + "/00.json"}


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="project-diagram-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_overloads_remain_ambiguous_and_async_is_not_invented(self):
        fixture(self.root)
        graph = build_graph(self.root)
        validate_graph(graph)
        self.assertEqual(graph["stats"]["symbol_count"], 3)
        self.assertEqual(len(graph["edges"]), 2)
        self.assertTrue(all(e["ambiguous"] and e["kind"] == "call" for e in graph["edges"]))
        self.assertEqual(graph["stats"]["stale_source_count"], 0)

    def test_mixed_platforms_and_explicit_bridge(self):
        bridge = {"id": "channel", "from": {"platform": "flutter", "qualified_name": "demo.run"},
                  "to": {"platform": "android_native", "symbol_id": "run"}}
        fixture(self.root, bridges=[bridge])
        fixture(self.root, "flutter", "flutter")
        graph = build_graph(self.root)
        validate_graph(graph)
        self.assertEqual(graph["stats"]["symbol_count"], 6)
        bridges = [e for e in graph["edges"] if e["kind"] == "bridge"]
        self.assertEqual(len(bridges), 1)
        self.assertTrue(bridges[0]["from"].startswith("flutter:"))
        self.assertTrue(bridges[0]["to"].startswith("android_native:"))
        only = build_graph(self.root, "flutter")
        self.assertEqual(only["stats"]["symbol_count"], 3)

    def test_prose_flow_is_preserved_without_guessed_symbol(self):
        fixture(self.root, flows=[{"id": "flow", "name": "Flow", "steps": ["start -> finish", "demo.run"]}])
        steps = build_graph(self.root)["flows"][0]["steps"]
        self.assertEqual(steps[0]["label"], "start -> finish")
        self.assertEqual(steps[0]["symbol_ids"], [])
        self.assertEqual(len(steps[1]["symbol_ids"]), 1)

    def test_structured_step_respects_explicit_platform(self):
        fixture(self.root, flows=[{"id": "flow", "steps": [{"qualified_name": "demo.run", "platform": "flutter", "label": "Flutter"}]}])
        fixture(self.root, "flutter", "flutter")
        step = build_graph(self.root)["flows"][0]["steps"][0]
        self.assertEqual(len(step["symbol_ids"]), 1)
        self.assertTrue(step["symbol_ids"][0].startswith("flutter:"))

    def test_navigation_uses_recorded_routes_without_ordering_branches(self):
        fixture(self.root, flows=[
            {"id": "start", "route": "routeA", "entry_symbol": "demo.run",
             "actions": [{"id": "actionToB", "destination": "@id/routeB"}], "evidence_file": "nav.xml"},
            {"id": "end", "route": "routeB", "entry_symbol": "demo.save"},
        ])
        graph = build_graph(self.root)
        navigation = [e for e in graph["edges"] if e["kind"] == "navigation"]
        self.assertEqual(len(navigation), 2)  # The target is an overloaded qualified name.
        self.assertTrue(all(e["ambiguous"] for e in navigation))
        self.assertTrue(all(e["label"] == "actionToB" for e in navigation))
        self.assertTrue(all(any(item["path"] == "nav.xml" for item in e["evidence"]) for e in navigation))
        self.assertTrue(all(not flow["steps"] for flow in graph["flows"]))

    def test_stale_source_propagates_without_modification(self):
        paths = fixture(self.root)
        (self.root / paths["source"]).write_text("// changed\n", encoding="utf-8")
        graph = build_graph(self.root)
        self.assertEqual(graph["stats"]["stale_source_count"], 1)
        self.assertTrue(all(n["stale"] for n in graph["nodes"]))
        self.assertIn("stale-source", [w["code"] for w in graph["warnings"]])
        self.assertEqual((self.root / paths["source"]).read_text(), "// changed\n")

    def test_short_names_are_not_guessed(self):
        fixture(self.root, symbols=[{"symbol_id": "run", "name": "run", "qualified_name": "demo.run", "calls": ["run"]}])
        graph = build_graph(self.root)
        self.assertEqual(graph["edges"], [])
        self.assertEqual(graph["stats"]["unresolved_count"], 1)

    def test_bad_generation_and_old_schema_rejected(self):
        paths = fixture(self.root)
        manifest = json.loads((self.root / paths["manifest"]).read_text())
        manifest["generation"] = 8
        write_json(self.root, paths["manifest"], manifest)
        with self.assertRaises(GraphError):
            build_graph(self.root)
        manifest["schema"] = "code-index-manifest-v2"
        write_json(self.root, paths["manifest"], manifest)
        with self.assertRaises(GraphError):
            build_graph(self.root)

    def test_missing_shard_and_path_escape_rejected(self):
        paths = fixture(self.root)
        route = json.loads((self.root / paths["routes"]).read_text())
        for unsafe in (".ai/indexes/missing.json", "../outside.json", "C:/outside.json"):
            route["sources"][0]["architecture_shard"]["path"] = unsafe
            write_json(self.root, paths["routes"], route)
            with self.assertRaises(GraphError):
                build_graph(self.root)

    def test_broken_symbol_ownership_rejected(self):
        paths = fixture(self.root)
        shard = json.loads((self.root / paths["shard"]).read_text())
        shard["symbols"][0]["file"] = "some/other.kt"
        write_json(self.root, paths["shard"], shard)
        with self.assertRaises(GraphError):
            build_graph(self.root)

    def test_export_does_not_mutate_indexes_and_refuses_overwrite(self):
        fixture(self.root)
        before = {str(p): p.read_bytes() for p in (self.root / ".ai/indexes").rglob("*.json")}
        output = self.root / "out/project.html"
        receipt = render(self.root, output, explorer=True)
        self.assertEqual(receipt["checks"]["graph_integrity"], "pass")
        self.assertTrue(output.is_file())
        self.assertEqual(before, {str(p): p.read_bytes() for p in (self.root / ".ai/indexes").rglob("*.json")})
        digest = hashlib.sha256(output.read_bytes()).hexdigest()
        self.assertEqual(receipt["sha256"], digest)
        with self.assertRaises(GraphError):
            render(self.root, output, explorer=True)
        self.assertEqual(hashlib.sha256(output.read_bytes()).hexdigest(), digest)
        with self.assertRaises(GraphError):
            render(self.root, self.root / ".ai/indexes/diagram.html", explorer=True)

    def test_embedding_prevents_script_injection(self):
        payload = {"text": '</script><script>alert("x")</script>&\u2028'}
        exported = embed_graph('<script type="application/json">__PROJECT_GRAPH_JSON__</script>', payload)
        self.assertEqual(exported.count("</script>"), 1)
        embedded = exported.split(">", 1)[1].rsplit("<", 1)[0]
        self.assertEqual(json.loads(embedded), payload)

    def test_empty_project_fails_actionably(self):
        with self.assertRaisesRegex(GraphError, "V4"):
            build_graph(self.root)

    def test_atomic_write_does_not_clobber(self):
        output = self.root / "out.txt"
        write_atomic(output, "first")
        with self.assertRaises(GraphError):
            write_atomic(output, "second")
        self.assertEqual(output.read_text(), "first")
        self.assertFalse(list(self.root.glob("*.tmp")))

    def reader_story(self):
        refs = [{"platform": "android_native", "qualified_name": "demo.run"}]
        return {"schema": "project-story-v1", "title": "Hiểu ứng dụng", "summary": "Ứng dụng biến lựa chọn thành kết quả.",
                "reader_goal": "Hiểu một thao tác chạy thế nào.", "scope": "Một chức năng minh họa.",
                "components": [{"id": "work", "title": "Xử lý lựa chọn", "role": "service", "description": "Tạo kết quả cho người dùng.", "refs": refs}],
                "relationships": [], "journeys": [{"id": "do", "title": "Thực hiện một lựa chọn", "purpose": "Tạo kết quả", "outcome": "Người dùng nhận kết quả.",
                    "refs": refs, "steps": [{"component": "work", "title": "Xử lý", "description": "Chuyển lựa chọn thành kết quả.", "refs": refs}]}],
                "change_guide": [{"question": "Muốn đổi cách xử lý?", "component": "work", "explanation": "Bắt đầu từ phần xử lý lựa chọn.", "refs": refs}],
                "supporting": [], "boundaries": ["Không mô tả toàn bộ project."]}

    def test_default_requires_explicit_model(self):
        fixture(self.root)
        with self.assertRaisesRegex(GraphError, "architecture"):
            render(self.root, self.root / "overview.html")
        self.assertFalse((self.root / "overview.html").exists())

    def test_reader_story_resolves_evidence_without_exporting_raw_index(self):
        fixture(self.root)
        story = self.reader_story()
        compiled = resolve_story(story, build_graph(self.root), self.root)
        self.assertEqual(compiled["schema"], "project-overview-v1")
        self.assertNotIn("nodes", compiled)
        self.assertNotIn("qualified_name", json.dumps(compiled))
        self.assertTrue(compiled["components"][0]["evidence"][0]["path"].endswith("Demo.kt"))

    def test_reader_overview_renders_as_default_supported_mode(self):
        fixture(self.root)
        story_path = self.root / "story.json"
        write_json(self.root, "story.json", self.reader_story())
        output = self.root / "overview.html"
        receipt = render(self.root, output, story_path=story_path)
        self.assertEqual(receipt["mode"], "overview")
        self.assertEqual(receipt["checks"]["story_references"], "pass")
        html = output.read_text(encoding="utf-8")
        self.assertIn('"schema":"project-overview-v1"', html)
        self.assertNotIn('id="platform-filter"', html)
        self.assertNotIn('"schema":"project-diagram-v1"', html)

    def test_reader_story_rejects_invented_components_and_references(self):
        fixture(self.root)
        graph = build_graph(self.root)
        story = self.reader_story()
        story["journeys"][0]["steps"][0]["component"] = "invented"
        with self.assertRaises(GraphError):
            resolve_story(story, graph, self.root)
        story = self.reader_story()
        story["components"][0]["refs"] = [{"qualified_name": "not.in.the.index"}]
        with self.assertRaises(GraphError):
            resolve_story(story, graph, self.root)

    def test_reader_story_rejects_path_escape_and_empty_evidence(self):
        fixture(self.root)
        graph = build_graph(self.root)
        for refs in ([], [{"file": "../outside.kt"}], [{"file": "C:/outside.kt"}]):
            story = self.reader_story()
            story["components"][0]["refs"] = refs
            with self.assertRaises(GraphError):
                resolve_story(story, graph, self.root)

    def architecture(self):
        refs = [{"qualified_name": "demo.run"}]
        return {"schema": "project-architecture-v1", "title": "Demo architecture", "subtitle": "Concrete class dependencies",
                "canvas": {"width": 640, "height": 220},
                "groups": [{"id": "app", "label": "app", "x": 0, "y": 0, "width": 640, "height": 220}],
                "nodes": [{"id": "a", "label": "Caller", "role": "ui", "group": "app", "x": 20, "y": 50, "width": 200, "height": 100,
                           "description": "Caller", "members": ["run"], "refs": refs},
                          {"id": "b", "label": "Target", "role": "repository", "group": "app", "x": 420, "y": 50, "width": 200, "height": 100,
                           "description": "Target", "members": ["save"], "refs": refs}],
                "edges": [{"id": "call", "from": "a", "to": "b", "kind": "call", "label": "save()", "description": "Calls save",
                           "points": [[220, 100], [420, 100]], "label_x": 320, "label_y": 85, "refs": refs}], "notes": []}

    def test_architecture_renders_concrete_graph(self):
        fixture(self.root)
        write_json(self.root, "architecture.json", self.architecture())
        output = self.root / "architecture.html"
        receipt = render(self.root, output, architecture_path=self.root / "architecture.json")
        self.assertEqual(receipt["mode"], "architecture")
        self.assertEqual(receipt["checks"]["architecture_geometry_and_references"], "pass")
        html = output.read_text(encoding="utf-8")
        self.assertIn('id="architecture-svg"', html)
        self.assertIn('"schema":"project-architecture-view-v1"', html)
        self.assertNotIn('id="journey-tabs"', html)

    def test_architecture_rejects_diagonal_and_wrong_endpoint_routes(self):
        fixture(self.root)
        graph = build_graph(self.root)
        model = self.architecture()
        model["edges"][0]["points"][-1] = [420, 120]
        with self.assertRaisesRegex(GraphError, "orthogonal"):
            resolve_architecture(model, graph, self.root)
        model = self.architecture()
        model["edges"][0]["points"][0] = [100, 100]
        with self.assertRaisesRegex(GraphError, "boundaries"):
            resolve_architecture(model, graph, self.root)

    def test_architecture_rejects_edge_through_a_node(self):
        fixture(self.root)
        graph = build_graph(self.root)
        model = self.architecture()
        model["nodes"].append({**model["nodes"][0], "id": "blocker", "x": 270, "y": 60, "width": 100, "height": 90})
        with self.assertRaisesRegex(GraphError, "crosses node blocker"):
            resolve_architecture(model, graph, self.root)

    def ads(self):
        return {'schema': 'project-ads-v1', 'title': 'Ads demo',
                'variants': {'demo': {'enabled': False, 'resources': {'shared': ''}, 'source': 'app/src/main/java/demo/Demo.kt'}},
                'placements': [{'id': 'one', 'screens': ['FirstScreen', 'SecondScreen', 'FirstScreen'],
                                'event': 'Back', 'key': 'shared', 'type': 'Interstitial', 'condition': 'When eligible',
                                'sources': [{'file': 'app/src/main/java/demo/Demo.kt', 'line': 1}]}]}

    def test_ads_workspace_renders_shared_key_without_mutating_model(self):
        fixture(self.root)
        model = self.ads()
        resolved = resolve_ads(model, self.root)
        self.assertEqual(resolved['placements'][0]['screens'], ['FirstScreen', 'SecondScreen'])
        self.assertEqual(len(model['placements'][0]['screens']), 3)
        write_json(self.root, 'architecture.json', self.architecture())
        write_json(self.root, 'ads.json', model)
        output = self.root / 'workspace.html'
        receipt = render(self.root, output, architecture_path=self.root/'architecture.json', ads_path=self.root/'ads.json')
        self.assertEqual(receipt['mode'], 'architecture-ads')
        html = output.read_text(encoding='utf-8')
        self.assertIn("view:'architecture'", html)
        self.assertIn('architectureHtml', html)
        self.assertIn('selectKey', html)
        self.assertEqual(receipt['sha256'], hashlib.sha256(output.read_bytes()).hexdigest())

    def test_ads_rejects_missing_key_and_invalid_source(self):
        fixture(self.root)
        for field, value in [('key', 'absent'), ('sources', [{'file': '../outside.txt', 'line': 1}]),
                             ('sources', [{'file': 'app/src/main/java/demo/Demo.kt', 'line': 1000}]),
                             ('screens', [''])]:
            model = self.ads()
            model['placements'][0][field] = value
            with self.assertRaises(GraphError):
                resolve_ads(model, self.root)

    def test_ads_requires_architecture_and_ignores_injected_html(self):
        fixture(self.root)
        with self.assertRaisesRegex(GraphError, 'requires --architecture'):
            render(self.root, self.root/'bad.html', explorer=True, ads_path=self.root/'ads.json')
        model = self.ads()
        model['architectureHtml'] = '<script>untrusted</script>'
        self.assertNotIn('architectureHtml', resolve_ads(model, self.root))

    def test_architecture_rejects_overlapping_nodes(self):
        fixture(self.root)
        graph = build_graph(self.root)
        model = self.architecture()
        model["nodes"][1]["x"] = 190
        with self.assertRaisesRegex(GraphError, "Overlapping"):
            resolve_architecture(model, graph, self.root)


if __name__ == "__main__":
    unittest.main(verbosity=2)
