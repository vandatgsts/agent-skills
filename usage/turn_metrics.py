"""Numeric turn metrics. Never persist command text, messages or tool results."""
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

ROOTS = [Path.home()/".agents/skills", Path.home()/".codex/skills"]
VERSION = 3

KEYS = ("input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
FIELDS = (*KEYS, "uncached_input_tokens", "calls", "spawn_requests", "repeated_calls",
          "repeated_reads", "repeated_checks", "retry_after_error", "no_source_results",
          "assembly_calls", "phases", "skill_files", "windows", "skill_versions", "skill_activity",
          "phase_bytes", "repeated_skill_reads", "counter_reset", "identical_results")
PATTERNS = [
    ("git", r"\bgit\s+(?:push|commit|fetch|status|diff|log|add|ls-remote)\b"),
    ("index_sync", r"(?:sync_v5|index_project|index_\w+_v4)\.py"),
    ("test_selection", r"select_tests\.py"),
    ("index", r"(?:lookup_v5)\.py|\.ai[/\\]indexes"),
    ("test", r"\b(?:flutter test|pytest|unittest|test\w*UnitTest|connected\w*AndroidTest)\b"),
    ("build", r"\b(?:assemble\w+|compile\w*Kotlin|flutter build|gradlew)\b"),
    ("docs", r"SKILL\.md|AGENTS\.md"),
    ("read", r"\b(?:Get-Content|Select-String|rg|read_text)\b"),
    ("edit", r"apply_patch|write_text|Set-Content"),
]


def elapsed(a, b):
    return max(0, round((datetime.fromisoformat(b) - datetime.fromisoformat(a)).total_seconds()*1000))


def start(state):
    state["result_hashes"] = {}
    for key in ("names", "labels", "skill_versions", "skill_activity", "windows", "phase_bytes"):
        state.pop(key, None)
    state.update(stats=dict.fromkeys(FIELDS[5:13], 0), seen={}, failed={}, waiting={},
                 baseline=state.get("last", {}), reported={}, skills={}, phases={})


def commands(tool, raw):
    if tool == "exec_command":
        try:
            cmd = json.loads(raw).get("cmd", "")
            return re.split(r"""@['"]\s*\r?\n""", cmd)[0] if isinstance(cmd, str) else ""
        except (ValueError, AttributeError):
            return ""
    if tool != "exec" or "apply_patch(" in raw:
        return ""
    # Recognize literal command arguments only. Skip here-strings containing examples.
    chunks = re.findall(r"""(?:cmd\s*:\s*|eval\(load\(['"]ps['"]\)\)\s*\(\s*)(?:String.raw)?([\x60"'])(.*?)\1""", raw, re.S)
    return "\n".join(re.split(r"""@['"]\s*\n""", cmd)[0] for _, cmd in chunks)


def version(folder, timestamp):
    """Fingerprint installed instructions, references and scripts once per turn."""
    digest = hashlib.sha256()
    try:
        for path in sorted(folder.rglob("*")):
            rel = path.relative_to(folder)
            if (path.suffix not in {".md", ".py", ".yaml", ".ps1", ".sh"} or
                    "tests" in rel.parts or not path.is_file()):
                continue
            if path.is_symlink() or path.stat().st_mtime > datetime.fromisoformat(timestamp).timestamp():
                return None
            digest.update(rel.as_posix().encode() + b"\0")
            digest.update(hashlib.sha256(path.read_bytes()).digest())
        return digest.hexdigest()[:16]
    except OSError:
        return None


def evidence(state, cmd, timestamp):
    names = set(re.findall(r"[/\\]([a-z0-9_-]{1,64})[/\\](?:SKILL\.md|scripts[/\\]|references[/\\])", cmd))
    names.update(re.findall(r"# usage-skill=([a-z0-9_-]{1,64})\b", cmd))
    if re.search(r"\b(?:lookup_v5|select_tests|sync_v5)\.py\b", cmd):
        names.add("symbol-indexing")
    matched = []
    for name in sorted(names):
        folder = next((r/name for r in reversed(ROOTS) if (r/name/"SKILL.md").is_file()), None)
        if not folder:
            continue
        matched.append(name)
        versions = state.setdefault("skill_versions", {})
        if name not in versions:
            versions[name] = version(folder, timestamp)
        entry = state.setdefault("skill_activity", {}).setdefault(name, dict(
            calls=0, paired=0, ms=0, bytes=0, first=timestamp, last=timestamp))
        entry["calls"] += 1
        entry["last"] = timestamp
    return matched


def mark(state, names, phase):
    state["names"] = sorted(set(state.get("names", [])) | set(names))
    state["labels"] = sorted(set(state.get("labels", [])) | {phase})


def observe(state, obj):
    p = obj["payload"]
    kind = p.get("type")
    if kind == "token_count":
        total = (p.get("info") or {}).get("total_token_usage") or {}
        if isinstance(total.get("total_tokens"), int):
            # A total-only event is still a baseline, not a fresh session.
            if "stats" in state:
                delta = total["total_tokens"] - state.get("last", {}).get("total_tokens", 0)
                if delta < 0:
                    state["stats"]["counter_reset"] = True
                    state["windows"] = []
                elif delta and not state["stats"].get("counter_reset"):
                    state.setdefault("windows", []).append(
                        [delta, state.pop("names", []), state.pop("labels", [])])
            state["last"] = {k: total[k] for k in (*KEYS, "total_tokens")
                             if isinstance(total.get(k), int)}
            if "stats" in state:
                state["reported"] = state["last"]
        return
    if "stats" not in state or obj["type"] != "response_item":
        return
    stats = state["stats"]
    cid = p.get("call_id")
    if kind in ("function_call", "custom_tool_call"):
        tool = p.get("name", "")
        raw = str(p.get("input") or p.get("arguments") or "")
        cmd = commands(tool, raw)
        phase = next((k for k, pattern in PATTERNS if re.search(pattern, cmd, re.I)), "other")
        if tool == "apply_patch" or (tool == "exec" and "apply_patch(" in raw):
            phase = "edit"
        if tool == "spawn_agent":
            stats["spawn_requests"] += 1
            phase = "delegate"
        elif tool == "wait_agent":
            phase = "wait"
        if "# usage-phase=analysis" in cmd:
            phase = "analysis"
        names = evidence(state, cmd, obj["timestamp"])
        mark(state, names, phase)
        digest = hashlib.sha256((tool + "\0" + raw).encode()).hexdigest()
        stats["calls"] += 1
        if raw and digest in state["seen"]:
            stats["repeated_calls"] += 1
            stats["repeated_reads"] += int(phase in ("read", "docs"))
            stats["repeated_checks"] += int(phase in ("index", "index_sync", "test_selection", "test", "build"))
            stats["retry_after_error"] += int(state["failed"].get(digest, False))
        state["seen"][digest] = True
        if phase in ("docs", "read", "index"):
            for skill in set(re.findall(r"[/\\]([a-z0-9_-]{1,64})[/\\]SKILL\.md\b", cmd)):
                if any((r / skill / "SKILL.md").is_file() for r in ROOTS):
                    if skill in state["skills"]:
                        stats["repeated_skill_reads"] = stats.get("repeated_skill_reads", 0) + 1
                    state["skills"][skill] = state["skills"].get(skill, 0) + 1
        if re.search(r"\bgradlew?(?:\.bat)?\s+[^;\n]*\bassemble\w*\b|\bflutter\s+build\s+apk\b", cmd, re.I):
            stats["assembly_calls"] += 1
        row = state["phases"].setdefault(phase, [0, 0, 0])
        row[0] += 1
        if cid:
            state["waiting"][cid] = (obj["timestamp"], phase, digest, names)
    elif kind in ("function_call_output", "custom_tool_call_output"):
        item = state["waiting"].pop(cid, None)
        if item:
            ts, phase, digest, *extra = item
            row = state["phases"][phase]
            row[1] += 1
            row[2] += elapsed(ts, obj["timestamp"])
            result = str(p.get("output", ""))
            size = len(result.encode("utf8", errors="replace"))
            if size and phase in {"index", "test", "docs", "read", "build", "test_selection"}:
                hashes = state.setdefault("result_hashes", {})
                fingerprint = hashlib.sha256(result.encode("utf8", errors="replace")).hexdigest()
                if hashes.get(digest) == fingerprint:
                    stats["identical_results"] = stats.get("identical_results", 0) + 1
                hashes[digest] = fingerprint
            sizes = state.setdefault("phase_bytes", {})
            sizes[phase] = sizes.get(phase, 0) + size
            names = extra[0] if extra else []
            mark(state, names, phase)
            for name in names:
                entry = state["skill_activity"][name]
                entry["last"] = obj["timestamp"]
                entry["paired"] += 1
                entry["bytes"] += size
                entry["ms"] += elapsed(ts, obj["timestamp"])
            state["failed"][digest] = bool(re.search(r"exit_code\D{1,5}[1-9]|Script failed", result))
            if phase == "test" and re.search(r"(?:^|\s):[\w:.-]*[Tt]est[\w.-]*\s+NO-SOURCE\b", result):
                stats["no_source_results"] += 1


def snapshot(state):
    out = state["stats"].copy()
    for k in KEYS:
        now = state["reported"].get(k)
        prev = state["baseline"].get(k)
        if now is not None and (prev is not None or not state["baseline"]):
            delta = now - (prev or 0)
            if delta >= 0:
                out[k] = delta
    if out.get("counter_reset") or state["reported"].get("total_tokens", 0) < state["baseline"].get("total_tokens", 0):
        for k in KEYS:
            out.pop(k, None)
    if out.get("input_tokens", -1) >= out.get("cached_input_tokens", 0) and "cached_input_tokens" in out:
        out["uncached_input_tokens"] = out["input_tokens"] - out["cached_input_tokens"]
    out.update(phases=state["phases"], skill_files=state["skills"])
    for key in ("skill_versions", "skill_activity", "windows", "phase_bytes"):
        out[key] = state.get(key, [] if key == "windows" else {})
    out.setdefault("repeated_skill_reads", 0)
    out.setdefault("identical_results", 0)
    return json.dumps(out, separators=(",", ":"))


def explain(rows, limit):
    totals = {}
    for k in FIELDS[:13]:
        values = [r[7].get(k) for r in rows]
        known = [n for n in values if n is not None]
        if known:
            totals[k] = sum(known)
            print(k, totals[k], "covered", len(known), "/", len(rows))
    phases, skills = {}, {}
    for r in rows:
        for k, vals in r[7].get("phases", {}).items():
            a = phases.setdefault(k, [0, 0, 0])
            for i, n in enumerate(vals):
                a[i] += n
        for k, n in r[7].get("skill_files", {}).items():
            skills[k] = skills.get(k, 0) + n
    for k, (n, paired, ms) in sorted(phases.items(), key=lambda kv: -kv[1][2])[:limit]:
        print("estimated phase", k, "calls", n, "paired", paired, "summed latency seconds", ms/1000)
    for k, n in sorted(skills.items(), key=lambda kv: -kv[1])[:limit]:
        print("skill path mentions", k, n)
