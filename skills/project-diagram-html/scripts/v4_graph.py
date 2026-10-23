"""Read source-owned V4 indexes into a compact, evidence-backed diagram model.

No project files are written. The graph is an export, not an intermediate index.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath, PureWindowsPath


class GraphError(Exception):
    """Invalid or unsafe index input; repair/validate the index, then retry."""


def _items(value):
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _role(record):
    """Presentation heuristic only; never used to infer relationships."""
    text = " ".join(str(record.get(k, "")) for k in
                    ("name", "qualified_name", "type", "signature", "layer", "concern")).lower()
    rules = (
        ("bridge", ("methodchannel", "eventchannel", "platform_channel", "platform-bridge")),
        ("repository", ("repository",)),
        ("database", ("database", "sqlite", "postgres", "roomdatabase", " dao", "redis")),
        ("state", ("viewmodel", "stateflow", "sharedflow", "getxcontroller", "controller", "binding")),
        ("service", ("service", "manager", "api/network", "api-network", "worker")),
        ("model", ("data class", "model", "enum", "dto", "entity")),
        ("ui", ("fragment", "activity", "widget", "screen", "presentation", "lifecycle-ui", "view")),
    )
    return next((role for role, words in rules if any(w in text for w in words)), "other")


def _compact(record, keys):
    return {k: record[k] for k in keys if k in record and record[k] not in (None, "", [], {})}


class _Reader:
    def __init__(self, root):
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise GraphError(f"Project root does not exist: {self.root}")
        self.nodes = {}
        self.edges = {}
        self.flows = []
        self.warnings = []
        self.warning_groups = defaultdict(lambda: {"count": 0, "examples": []})
        self.platforms = []
        self.manifest_snapshots = {}
        self.qualified = defaultdict(list)
        self.symbol_routes = {}
        self.file_nodes = {}
        self.pending = []
        self.named = []
        self.stale_count = 0
        self.unresolved_count = 0

    def path(self, value):
        if not isinstance(value, str) or not value or "\x00" in value:
            raise GraphError(f"Invalid index path: {value!r}")
        if PureWindowsPath(value).is_absolute() or PureWindowsPath(value).drive or PurePosixPath(value).is_absolute():
            raise GraphError(f"Index paths must be project-relative: {value!r}")
        candidate = (self.root / value.replace("\\", "/")).resolve()
        if not candidate.is_relative_to(self.root):
            raise GraphError(f"Index path escapes project root (including symlinks): {value!r}")
        return candidate

    def relative(self, value):
        return self.path(value).relative_to(self.root).as_posix()

    def load(self, path, schema, platform=None, snapshot=False):
        full = self.path(path)
        try:
            raw = full.read_bytes()
            obj = json.loads(raw.decode("utf-8-sig"))
        except (OSError, UnicodeError, ValueError) as exc:
            raise GraphError(f"Cannot read V4 index {path}: {exc}. Run the platform index validator.") from exc
        if not isinstance(obj, dict) or obj.get("schema") != schema:
            raise GraphError(f"Unsupported/corrupt schema in {path}; expected {schema}.")
        if platform and obj.get("platform") != platform:
            raise GraphError(f"Platform mismatch in {path}: expected {platform}.")
        self.metadata_paths(obj)
        if snapshot:
            self.manifest_snapshots[path] = hashlib.sha256(raw).digest()
        return obj

    def records(self, obj, key, path):
        values = obj.get(key)
        if not isinstance(values, list) or any(not isinstance(v, dict) for v in values):
            raise GraphError(f"Invalid {key} array in {path}.")
        return values

    def scan(self, directory, optional=False):
        folder = self.path(directory)
        if not folder.is_dir():
            if optional and not folder.exists():
                return
            raise GraphError(f"Missing declared V4 directory: {directory}. Validate/rebuild the index.")
        for child in sorted(folder.rglob("*.json")):
            # Validate before opening even when a declared directory contains a symlink.
            yield self.relative(child.relative_to(self.root).as_posix())

    def warn(self, code, message, source=None):
        group = self.warning_groups[(code, message)]
        group["count"] += 1
        if source and len(group["examples"]) < 5:
            group["examples"].append(source)

    @staticmethod
    def evidence(path, start=None, end=None):
        return {"path": path, "start_line": start, "end_line": end}

    def node(self, node_id, label, kind, platform, module, feature, parent="", record=None,
             file="", stale=False, evidence=None, details=None):
        record = record or {}
        result = {"id": node_id, "label": label, "kind": kind, "role": _role(record),
                  "platform": platform, "module": module, "feature": feature, "parent": parent,
                  "file": file, "start_line": record.get("start_line"), "end_line": record.get("end_line"),
                  "qualified_name": record.get("qualified_name", ""), "signature": record.get("signature", ""),
                  "purpose": record.get("purpose", ""), "tags": _items(record.get("tags", record.get("keywords", []))),
                  "details": details or {}, "evidence": evidence or [], "stale": stale}
        if node_id in self.nodes:
            raise GraphError(f"Duplicate graph identity: {node_id}")
        self.nodes[node_id] = result
        return result

    def read_platform(self, selector):
        arch_path = f".ai/indexes/codeindex_{selector}.json"
        sym_path = f".ai/indexes/symbols/{selector}_symbols.json"
        a = self.load(arch_path, "code-index-manifest-v4", snapshot=True)
        p = a.get("platform")
        if p not in ({"android_native", "android"} if selector == "android" else {"flutter"}):
            raise GraphError(f"Unexpected platform {p!r} in {arch_path}.")
        s = self.load(sym_path, "code-symbol-manifest-v4", p, snapshot=True)
        if a.get("version") != 4 or s.get("version") != 4 or a.get("generation") != s.get("generation"):
            raise GraphError(f"V4 manifest generation/version mismatch for {selector}; finish index update then retry.")
        for manifest, key, expected in ((a, "symbol_manifest", sym_path), (s, "index_manifest", arch_path)):
            if self.relative(manifest.get(key, "")) != expected:
                raise GraphError(f"Paired manifest reference mismatch: {key}.")
        layout = a.get("layout", {})
        required = ("architecture_shards", "symbol_shards", "source_routes", "symbol_routes", "qualified_routes",
                    "feature_shards", "flow_shards", "bridge_shards")
        if not isinstance(layout, dict) or layout.get("strategy") != "source-owned-semantic-shards":
            raise GraphError(f"Invalid source-owned layout in {arch_path}.")
        for key in required:
            self.path(layout.get(key, ""))
            if s.get("layout", {}).get(key) != layout[key]:
                raise GraphError(f"Paired layout mismatch for {key} in {sym_path}.")
        platform_info = {"id": p, "label": "Android / Kotlin / Java" if selector == "android" else "Flutter / Dart",
                         "generation": a["generation"], "updated_at": a.get("updated_at", ""),
                         "counts": dict(a.get("stats", {}))}
        self.platforms.append(platform_info)
        sources = set()
        owned_ids = set()
        used_shards = set()
        for route_path in self.scan(layout["source_routes"]):
            bucket = self.load(route_path, "code-source-route-shard-v4", p)
            for route in self.records(bucket, "sources", route_path):
                source = self.relative(route.get("path", ""))
                if source in sources:
                    raise GraphError(f"Duplicate source ownership: {source}.")
                sources.add(source)
                source_full = self.path(source)
                stale = False
                if not source_full.is_file():
                    stale = True
                    self.warn("missing-source", "Indexed source is missing; diagram metadata is stale.", source)
                else:
                    digest = hashlib.sha256()
                    try:
                        with source_full.open("rb") as handle:
                            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                                digest.update(chunk)
                    except OSError as exc:
                        raise GraphError(f"Cannot hash indexed source {source}: {exc}") from exc
                    if digest.hexdigest() != route.get("source_hash"):
                        stale = True
                        self.warn("stale-source", "Source hash differs from V4 index; refresh affected source indexes.", source)
                self.stale_count += int(stale)
                arch_ref = route.get("architecture_shard", {})
                if not isinstance(arch_ref, dict):
                    raise GraphError(f"Malformed architecture reference for {source}.")
                ap = self.relative(arch_ref.get("path", ""))
                self.require_under(ap, layout["architecture_shards"])
                arch = self.load(ap, "code-architecture-shard-v4", p)
                if arch.get("source") != source or arch.get("id") != arch_ref.get("id"):
                    raise GraphError(f"Architecture ownership mismatch: {ap}.")
                files = self.records(arch, "files", ap)
                if len(files) != 1 or self.relative(files[0].get("path", "")) != source:
                    raise GraphError(f"Source-owned architecture must contain exactly {source}: {ap}.")
                record = files[0]
                module = str(record.get("module", arch.get("module", "project")))
                feature = str(record.get("feature", arch.get("feature", "general")))
                fid = f"{p}:feature:{module}/{feature}"
                if fid not in self.nodes:
                    self.node(fid, feature, "feature", p, module, feature,
                              record={"layer": record.get("layer", "")}, details={"grouping": "indexed module/feature"})
                file_id = f"{p}:file:{source}"
                file_node = self.node(file_id, Path(source).name, "file", p, module, feature, fid, record, source,
                                     stale, [self.evidence(source), self.evidence(ap)],
                                     _compact(record, ("language", "package", "layer", "imports", "exports", "routes", "risks", "notes", "related_files")))
                self.file_nodes[(p, source)] = file_id
                self.nodes[fid]["stale"] |= stale
                self.pending.append((p, file_id, _compact(record, ("imports", "exports", "related_files", "routes"))))
                route_ids = route.get("symbol_ids")
                if not isinstance(route_ids, list) or len(set(route_ids)) != len(route_ids):
                    raise GraphError(f"Invalid owned symbol IDs for {source}.")
                source_ids = set()
                for ref in self.records(route, "symbol_shards", route_path):
                    sp = self.relative(ref.get("path", ""))
                    self.require_under(sp, layout["symbol_shards"])
                    if sp in used_shards:
                        raise GraphError(f"Symbol shard has multiple source owners: {sp}.")
                    used_shards.add(sp)
                    shard = self.load(sp, "code-symbol-shard-v4", p)
                    if shard.get("source") != source or shard.get("id") != ref.get("id"):
                        raise GraphError(f"Symbol shard ownership mismatch: {sp}.")
                    for symbol in self.records(shard, "symbols", sp):
                        sid = symbol.get("symbol_id")
                        if not isinstance(sid, str) or not sid or sid in owned_ids:
                            raise GraphError(f"Missing or duplicate symbol ID in {sp}.")
                        if symbol.get("file") != source or symbol.get("platform") != p or symbol.get("shard_ref") != shard["id"]:
                            raise GraphError(f"Symbol owner/platform/shard mismatch in {sp}: {sid}.")
                        start, end = symbol.get("start_line"), symbol.get("end_line")
                        if not isinstance(start, int) or not isinstance(end, int) or start < 1 or end < start:
                            raise GraphError(f"Invalid source line range for {sid} in {sp}.")
                        source_ids.add(sid)
                        owned_ids.add(sid)
                        nid = f"{p}:symbol:{sid}"
                        details = _compact(symbol, ("type", "owner", "language", "visibility", "parameters", "return_type", "is_suspend", "is_async", "calls", "called_by", "reads_state", "writes_state", "side_effects", "related_symbols", "related_files", "risks", "lifecycle", "thread_context", "relationship_scope", "navigation", "navigation_actions", "routes", "platform_channels", "method_channel", "event_channel", "api_calls", "storage_actions", "unresolved_calls", "callbacks", "events", "returns"))
                        self.node(nid, symbol.get("name", symbol.get("qualified_name", sid)), "symbol", p, module, feature,
                                  file_id, symbol, source, stale, [self.evidence(source, start, end), self.evidence(sp)], details)
                        self.symbol_routes[(p, sid)] = {"id": nid, "file": source, "qualified_name": symbol.get("qualified_name"), "shard_path": sp, "shard_ref": shard["id"]}
                        self.pending.append((p, nid, details))
                        self.unresolved_count += len(_items(symbol.get("unresolved_calls")))
                if source_ids != set(route_ids):
                    raise GraphError(f"Source route symbol ownership differs from shards: {source}.")
        route_seen = set()
        for rp in self.scan(layout["symbol_routes"], optional=not owned_ids):
            bucket = self.load(rp, "code-symbol-route-shard-v4", p)
            for target in self.records(bucket, "symbols", rp):
                sid = target.get("symbol_id")
                expected = self.symbol_routes.get((p, sid))
                self.check_target(target, expected, rp)
                if sid in route_seen:
                    raise GraphError(f"Duplicate symbol route: {sid}.")
                route_seen.add(sid)
        if route_seen != owned_ids:
            raise GraphError(f"Missing symbol routes for {p}; validate the index.")
        qualified_seen = set()
        qualified_ids = set()
        for rp in self.scan(layout["qualified_routes"], optional=not owned_ids):
            bucket = self.load(rp, "code-qualified-route-shard-v4", p)
            for entry in self.records(bucket, "qualified_names", rp):
                qname = entry.get("qualified_name")
                if not isinstance(qname, str) or not qname or qname in qualified_seen:
                    raise GraphError(f"Duplicate/invalid qualified-name route in {rp}.")
                qualified_seen.add(qname)
                for target in self.records(entry, "targets", rp):
                    sid = target.get("symbol_id")
                    expected = self.symbol_routes.get((p, sid))
                    self.check_target(target, expected, rp, qname)
                    if sid in qualified_ids:
                        raise GraphError(f"Duplicate qualified symbol target in {rp}: {sid}.")
                    qualified_ids.add(sid)
                    self.qualified[(p, qname)].append(expected["id"])
        if qualified_ids != owned_ids:
            raise GraphError(f"Missing qualified routes for {p}; validate the index.")
        actual = {"source_count": len(sources), "symbol_count": len(owned_ids)}
        for field, value in actual.items():
            for manifest in (a, s):
                if manifest.get("stats", {}).get(field) != value:
                    raise GraphError(f"Manifest {field} disagrees with owned records for {p}.")
        for name in ("feature", "flow", "bridge"):
            count = 0
            seen = set()
            for np in self.scan(layout[f"{name}_shards"], optional=not a.get("stats", {}).get(f"{name}_count", 0)):
                shard = self.load(np, f"code-{name}-shard-v4", p)
                for record in self.records(shard, f"{name}s", np):
                    rid = record.get("id")
                    if not isinstance(rid, str) or not rid or rid in seen:
                        raise GraphError(f"Missing/duplicate {name} ID in {np}.")
                    seen.add(rid)
                    count += 1
                    self.named.append((name, p, record, np))
            expected = a.get("stats", {}).get(f"{name}_count", 0)
            if count != expected:
                raise GraphError(f"Manifest {name}_count differs from named records for {p}.")
        return a.get("project_name", self.root.name)

    def require_under(self, path, directory):
        if not self.path(path).is_relative_to(self.path(directory)):
            raise GraphError(f"Shard {path} lies outside its declared directory {directory}.")

    def metadata_paths(self, value, key=""):
        """Validate path-bearing metadata without interpreting arbitrary prose as paths."""
        if isinstance(value, dict):
            for child_key, child in value.items():
                self.metadata_paths(child, child_key)
        elif isinstance(value, list):
            for child in value:
                self.metadata_paths(child, key)
        elif isinstance(value, str) and key in ("path", "file", "file_path", "shard_path", "related_files",
                                               "evidence_file", "summary_markdown", "index_manifest", "symbol_manifest"):
            if value:
                self.path(value)

    def check_target(self, target, expected, route_path, qualified=None):
        if not expected or any(target.get(k) != expected[k] for k in ("file", "shard_path", "shard_ref")):
            raise GraphError(f"Route target disagrees with source-owned shard in {route_path}.")
        self.path(target["file"])
        self.path(target["shard_path"])
        if (qualified if qualified is not None else target.get("qualified_name")) != expected["qualified_name"]:
            raise GraphError(f"Qualified-name ownership mismatch in {route_path}.")

    def resolve(self, platform, ref):
        if isinstance(ref, str):
            return list(self.qualified.get((platform, ref), []))
        if isinstance(ref, dict):
            other = ref.get("platform", platform)
            # Accept manifest platform IDs and common explicit Android alias.
            if other == "android" and any(v["id"] == "android_native" for v in self.platforms):
                other = "android_native"
            if isinstance(ref.get("symbol_id"), str):
                target = self.symbol_routes.get((other, ref["symbol_id"]))
                return [target["id"]] if target else []
            if isinstance(ref.get("qualified_name"), str):
                return list(self.qualified.get((other, ref["qualified_name"]), []))
        self.warn("unknown-reference", "An indexed reference has an unsupported shape; no relation was inferred.")
        return []

    def add_edge(self, start, end, kind, evidence, ambiguous=False, label=""):
        key = (start, end, kind, label)
        if key not in self.edges:
            stable = hashlib.sha256(json.dumps(key).encode()).hexdigest()[:20]
            self.edges[key] = {"id": f"edge:{stable}", "from": start, "to": end, "kind": kind,
                               "label": label or kind, "count": 0, "evidence": [], "ambiguous": False}
        edge = self.edges[key]
        edge["count"] += 1
        edge["ambiguous"] |= ambiguous
        for item in evidence:
            if item not in edge["evidence"]:
                edge["evidence"].append(item)

    def relationships(self):
        relations = {"calls": "call", "called_by": "call", "reads_state": "read", "writes_state": "write",
                     "related_symbols": "related", "navigation": "navigation", "navigation_actions": "navigation",
                     "callbacks": "event", "events": "event", "returns": "return"}
        for platform, nid, details in self.pending:
            node = self.nodes[nid]
            for field, kind in relations.items():
                for ref in _items(details.get(field)):
                    targets = self.resolve(platform, ref)
                    if not targets:
                        self.unresolved_count += 1
                        self.warn("unresolved-reference", "Indexed references could not be resolved through exact V4 routes; no targets were invented.", node["file"])
                    for target in targets:
                        start, end = (target, nid) if field == "called_by" else (nid, target)
                        explicit_kind = ref.get("kind") if isinstance(ref, dict) else None
                        actual_kind = explicit_kind if explicit_kind in ("async", "event", "return", "navigation", "bridge") else kind
                        self.add_edge(start, end, actual_kind, node["evidence"], len(targets) > 1)
            for field in ("imports", "exports"):
                for ref in _items(details.get(field)):
                    targets = self.resolve(platform, ref)
                    for target in targets:
                        self.add_edge(nid, self.nodes[target]["parent"], "import", node["evidence"], len(targets) > 1)
            for ref in _items(details.get("related_files")):
                if isinstance(ref, str):
                    path = self.relative(ref)
                    target = self.file_nodes.get((platform, path))
                    if target:
                        self.add_edge(nid, target, "related", node["evidence"])

    @staticmethod
    def route_id(value):
        """Normalize only explicit Android resource-ID prefixes, never symbol names."""
        if not isinstance(value, str) or not value:
            return None
        for prefix in ("@id/", "@+id/"):
            if value.startswith(prefix):
                return value[len(prefix):] or None
        return value

    def named_records(self):
        route_targets = defaultdict(set)
        for kind, platform, record, path in self.named:
            if kind not in ("feature", "flow"):
                continue
            route = self.route_id(record.get("route"))
            if route is not None:
                for ref in _items(record.get("entry_symbol")):
                    route_targets[(platform, route)].update(self.resolve(platform, ref))
        for kind, platform, record, path in self.named:
            self.metadata_paths(record)
            evidence = [self.evidence(path)]
            if isinstance(record.get("evidence_file"), str) and record["evidence_file"]:
                evidence.append(self.evidence(self.relative(record["evidence_file"])))
            refs = _items(record.get("entry_symbol"))
            targets = [nid for ref in refs for nid in self.resolve(platform, ref)]
            details = {k: v for k, v in record.items() if k not in ("id", "name", "steps")}
            if kind in ("feature", "flow"):
                for action in _items(record.get("actions")):
                    if not isinstance(action, dict):
                        self.warn("unknown-navigation-action", "An indexed navigation action has an unsupported shape; no route was inferred.", path)
                        continue
                    destination = self.route_id(action.get("destination"))
                    destinations = sorted(route_targets.get((platform, destination), [])) if destination else []
                    if not destinations or not targets:
                        self.unresolved_count += 1
                        self.warn("unresolved-navigation", "An indexed navigation action has no exact entry/destination route target; no edge was inferred.", path)
                    for start in targets:
                        for end in destinations:
                            label = str(action.get("id") or action.get("destination") or "navigation")
                            self.add_edge(start, end, "navigation", evidence,
                                          len(set(targets)) > 1 or len(destinations) > 1, label)
                if record.get("actions") and not record.get("steps"):
                    details["navigation_note"] = "Các lựa chọn điều hướng; không phải chuỗi liên tiếp"
            # Named metadata is kept once and remains visible even without a resolvable edge.
            if kind == "flow":
                steps = []
                for step in _items(record.get("steps")):
                    if isinstance(step, str):
                        steps.append({"label": step, "symbol_ids": self.resolve(platform, step), "evidence": evidence})
                    elif isinstance(step, dict):
                        refs = _items(step.get("symbols", step.get("symbol", [])))
                        if not refs and (step.get("qualified_name") or step.get("symbol_id")):
                            # Preserve explicit platform and symbol ID for cross-platform steps.
                            refs = [step]
                        ids = sorted({nid for ref in refs for nid in self.resolve(platform, ref)})
                        label = str(step.get("label", step.get("description", step.get("name", step.get("qualified_name", "Step")))))
                        steps.append({"label": label, "symbol_ids": ids, "evidence": evidence,
                                      "details": {k: v for k, v in step.items() if k not in ("label", "description", "name")}})
                    else:
                        self.warn("unknown-flow-step", "An indexed flow step has an unsupported shape; preserved as a label.", path)
                        steps.append({"label": str(step), "symbol_ids": [], "evidence": evidence})
                self.flows.append({"id": f"{platform}:flow:{record['id']}", "name": record.get("name", record["id"]),
                                   "platform": platform, "steps": steps, "details": details, "evidence": evidence})
            elif kind == "feature":
                parents = sorted({self.nodes[self.nodes[nid]["parent"]]["parent"] for nid in targets})
                if not parents:
                    feature_id = f"{platform}:named-feature:{record['id']}"
                    self.node(feature_id, record.get("name", record["id"]), "feature", platform, "indexed-features", record["id"],
                              record=record, evidence=evidence, details={"named_feature": details})
                for parent in parents:
                    self.nodes[parent]["details"].setdefault("named_features", []).append({"id": record["id"], "name": record.get("name", ""), "details": details, "evidence": evidence})
            else:
                bid = f"{platform}:bridge-record:{record['id']}"
                self.node(bid, record.get("name", record["id"]), "feature", platform, "indexed-bridges", record["id"],
                          record={"type": "platform-bridge"}, evidence=evidence, details={"bridge": details})
                # Only explicit endpoint pairs establish cross-platform edges.
                source, target = record.get("from"), record.get("to")
                if isinstance(source, dict) and isinstance(target, dict) and "platform" in source and "platform" in target:
                    starts, ends = self.resolve(platform, source), self.resolve(platform, target)
                    for start in starts:
                        for end in ends:
                            self.add_edge(start, end, "bridge", evidence, len(starts) > 1 or len(ends) > 1)

    def finish(self, name):
        self.relationships()
        self.named_records()
        if self.unresolved_count:
            self.warn("unresolved-summary", f"{self.unresolved_count} indexed unresolved calls/references remain; external APIs and dynamic dispatch are not graph targets.")
        for (code, message), values in sorted(self.warning_groups.items()):
            warning = {"code": code, "message": message, "count": values["count"]}
            if values["examples"]:
                warning["source"] = values["examples"][0]
                warning["examples"] = values["examples"]
            self.warnings.append(warning)
        for path, before in self.manifest_snapshots.items():
            try:
                after = hashlib.sha256(self.path(path).read_bytes()).digest()
            except OSError as exc:
                raise GraphError(f"Manifest changed during export: {path}. Retry after indexing completes.") from exc
            if before != after:
                raise GraphError(f"Manifest changed during export: {path}. Retry after indexing completes.")
        nodes = sorted(self.nodes.values(), key=lambda n: n["id"])
        stats = {"source_count": sum(n["kind"] == "file" for n in nodes),
                 "symbol_count": sum(n["kind"] == "symbol" for n in nodes),
                 "feature_count": sum(n["kind"] == "feature" for n in nodes),
                 "flow_count": len(self.flows), "edge_count": len(self.edges),
                 "unresolved_count": self.unresolved_count, "stale_source_count": self.stale_count}
        return {"schema": "project-diagram-v1", "project": {"name": name,
                "generated_at": datetime.now(timezone.utc).isoformat(), "platforms": self.platforms},
                "nodes": nodes, "edges": sorted(self.edges.values(), key=lambda e: e["id"]),
                "flows": sorted(self.flows, key=lambda f: f["id"]), "warnings": self.warnings, "stats": stats}


def build_graph(project_root: Path, platform: str = "all") -> dict:
    """Return an evidence-backed graph. Read-only; malformed/unsafe V4 fails closed.

    ``platform`` accepts all, android, android_native, or flutter. Missing platform
    pairs are skipped only for all; an incomplete pair is always an error.
    """
    platform = {"android_native": "android"}.get(platform, platform)
    if platform not in ("all", "android", "flutter"):
        raise GraphError(f"Unknown platform selector: {platform}. Use all/android/flutter.")
    reader = _Reader(project_root)
    names = []
    try:
        for selector in ("android", "flutter") if platform == "all" else (platform,):
            paths = (f".ai/indexes/codeindex_{selector}.json", f".ai/indexes/symbols/{selector}_symbols.json")
            found = [reader.path(p).is_file() for p in paths]
            if not any(found) and platform == "all":
                continue
            if not all(found):
                raise GraphError(f"Missing paired V4 manifests for {selector}: expected {' and '.join(paths)}.")
            names.append(reader.read_platform(selector))
        if not names:
            raise GraphError("No Android/Flutter V4 manifest pair found under .ai/indexes; initialize and validate indexes first.")
        return reader.finish(names[0])
    except (KeyError, TypeError, AttributeError) as exc:
        raise GraphError(f"Malformed indexed relationship metadata: {exc}. Validate the V4 index.") from exc
