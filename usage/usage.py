"""Local, incremental Codex turn accounting. Only store numeric usage and labels."""
import argparse
import csv
import json
import os
import sqlite3
import re
import insights
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID
import turn_metrics as metrics

HERE = Path(__file__).resolve().parent
HOME = HERE.parent
GROUPS = "index test build debug feature ui refactor research docs workflow other".split()


def locate(thread, saved):
    if saved and Path(saved).is_file():
        return Path(saved)
    for folder in ("sessions", "archived_sessions"):
        for candidate in (HOME / folder).rglob(f"*{thread}.jsonl"):
            return candidate
    raise FileNotFoundError(f"Missing log for {thread}")


def sync(db, thread, label=None):
    state = db.execute("SELECT path,pos,baseline,active,project FROM logs WHERE thread=?",
                       (thread,)).fetchone()
    saved, pos, base, active, project = state or (None, 0, 0, None, None)
    path = locate(thread, saved)
    saved_metrics = db.execute("SELECT state FROM progress WHERE thread=?", (thread,)).fetchone()
    state = json.loads(saved_metrics[0]) if saved_metrics else {}
    size = path.stat().st_size
    if state.get("version") != metrics.VERSION or size < pos:
        pos, base, active = 0, 0, None
        state = {}
    elif pos == size and saved == str(path):
        if active and label:
            db.execute("UPDATE tasks SET category=? WHERE thread=? AND id=? AND category<>?",
                       (label, thread, active, label))
        return
    with path.open("rb") as stream:
        stream.seek(pos)
        while True:
            line = stream.readline()
            if not line.endswith(b"\n"):
                break
            pos = stream.tell()
            if not any(key in line[:160] for key in (b'"session_meta"', b'"event_msg"', b'"response_item"')):
                continue
            if b'"response_item"' in line[:90] and b'call' not in line[:150]:
                continue
            obj = json.loads(line)
            data = obj["payload"]
            metrics.observe(state, obj)
            if obj["type"] == "session_meta":
                if data.get("id") != thread:
                    raise ValueError("Unexpected session ID")
                project = Path(data.get("cwd") or "unknown").name
                continue
            kind = data.get("type")
            turn = data.get("turn_id")
            if kind == "task_started" and turn:
                if active == turn:
                    continue
                active = turn
                metrics.start(state)
                db.execute("INSERT OR IGNORE INTO tasks(thread,id,project,started,baseline) VALUES(?,?,?,?,?)",
                           (thread, active, project, obj["timestamp"], base))
            elif kind == "token_count":
                total = (data.get("info") or {}).get("total_token_usage") or {}
                count = total.get("total_tokens")
                if isinstance(count, int):
                    if active:
                        db.execute("""UPDATE tasks SET tokens=CASE WHEN ?>=baseline
                                      THEN ?-baseline END WHERE thread=? AND id=?""",
                                   (None if state["stats"].get("counter_reset") else count, count, thread, active))
                    base = count
            elif kind in ("task_complete", "turn_aborted") and active and turn in (None, active):
                db.execute("INSERT OR REPLACE INTO details VALUES(?,?,?)",
                           (thread, active, metrics.snapshot(state)))
                state = {"last": state.get("last", {})}
                db.execute("UPDATE tasks SET ended=?,ms=?,status=? WHERE thread=? AND id=?",
                           (obj["timestamp"], data.get("duration_ms"), kind, thread, active))
                active = None
    if active and label:
        db.execute("UPDATE tasks SET category=? WHERE thread=? AND id=?", (label, thread, active))
    state["version"] = metrics.VERSION
    db.execute("INSERT OR REPLACE INTO progress VALUES(?,?)", (thread, json.dumps(state)))
    db.execute("INSERT OR REPLACE INTO logs VALUES(?,?,?,?,?,?)",
               (thread, str(path), pos, base, active, project))


def report(db, days, project, limit):
    cutoff = datetime.now().astimezone() - timedelta(days=days)
    rows = []
    pending = 0
    for name, turn, group, start, end, ms, tokens, status, payload in db.execute(
            """SELECT project,id,category,started,ended,ms,tokens,status,metrics
               FROM tasks LEFT JOIN details USING(thread,id) ORDER BY started"""):
        dt = datetime.fromisoformat(start).astimezone()
        if dt < cutoff or (project and project.casefold() != name.casefold()):
            continue
        if not end:
            pending += 1
            continue
        seconds = ms / 1000 if ms is not None else (datetime.fromisoformat(end) - dt).total_seconds()
        rows.append((dt.isoformat(timespec="seconds"), name, group, turn, round(seconds, 3), tokens, status, json.loads(payload or "{}")))
    out = HERE / ("report-" + datetime.now().strftime("%Y%m%d-%H%M%S-%f") + ".csv")
    with out.open("x", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(("local_start", "project", "category", "turn_id", "seconds", "tokens", "status", *metrics.FIELDS))
        for row in rows:
            values = [row[7].get(k) for k in metrics.FIELDS]
            writer.writerow(["'" + x if isinstance(x, str) and x.lstrip().startswith(("=", "+", "-", "@"))
                             else json.dumps(x) if isinstance(x, (dict, list)) else x for x in (*row[:7], *values)])
    metrics.explain(rows, limit)
    insights.explain(rows, limit)
    if days >= 14:
        insights.weekly(rows, limit, datetime.now().astimezone())
    print(out)
    print("completed/aborted:", len(rows), "pending:", pending,
          "missing tokens:", sum(r[5] is None for r in rows))
    for col, unit in ((4, "seconds"), (5, "tokens")):
        ranked = sorted((r for r in rows if r[col] is not None), key=lambda r: r[col], reverse=True)
        print(unit, "total", round(sum(r[col] for r in ranked), 3))
        groups = {}
        for r in ranked:
            key = (r[1], r[2])
            groups[key] = groups.get(key, 0) + r[col]
        for key, val in sorted(groups.items(), key=lambda x: -x[1])[:limit]:
            print("group", *key, round(val, 3))
        for r in ranked[:limit]:
            print("task", *r[:4], r[col])


def prune(db, now):
    """Keep incremental cursors, source logs and unfinished turns intact."""
    cutoff = now - timedelta(days=30)
    with db:
        db.execute("BEGIN IMMEDIATE")
        old = """SELECT thread,id FROM tasks WHERE status IN ('task_complete','turn_aborted')
                 AND julianday(ended) < julianday(?)"""
        db.execute("DELETE FROM details WHERE (thread,id) IN (" + old + ")", (cutoff.isoformat(),))
        deleted = db.execute("DELETE FROM tasks WHERE (thread,id) IN (" + old + ")",
                             (cutoff.isoformat(),)).rowcount
    for path in HERE.glob("report-*.csv"):
        if not re.fullmatch(r"report-\d{8}-\d{6}-\d{6}\.csv", path.name):
            continue
        try:
            if path.is_symlink() or not path.is_file() or path.stat().st_mtime >= cutoff.timestamp():
                continue
            with path.open("r", encoding="utf-8-sig") as stream:
                header = stream.readline(2048)
            if header.startswith("local_start,project,category,turn_id,seconds,tokens,status,"):
                path.unlink()
        except (OSError, UnicodeError):
            print("Skipped inaccessible local report.")
    pages = db.execute("PRAGMA freelist_count").fetchone()[0]
    if pages >= 256 and pages * 4 >= db.execute("PRAGMA page_count").fetchone()[0]:
        db.execute("VACUUM")
    return deleted


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["track", "report"])
    parser.add_argument("--category", choices=GROUPS)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--project")
    parser.add_argument("--top", type=int, default=5)
    args = parser.parse_args()
    if args.days < 1 or args.top < 1:
        parser.error("days and top must be positive")
    db = sqlite3.connect(HERE / "usage.sqlite", timeout=3)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS progress(thread TEXT PRIMARY KEY,state TEXT);
        CREATE TABLE IF NOT EXISTS details(thread TEXT,id TEXT,metrics TEXT,PRIMARY KEY(thread,id));
        CREATE TABLE IF NOT EXISTS logs(thread TEXT PRIMARY KEY,path TEXT,pos INTEGER,
          baseline INTEGER, active TEXT, project TEXT);
        CREATE TABLE IF NOT EXISTS tasks(thread TEXT,id TEXT,project TEXT,started TEXT,
          baseline INTEGER,category TEXT DEFAULT 'other',ended TEXT,ms INTEGER,tokens INTEGER,
          status TEXT DEFAULT 'pending',PRIMARY KEY(thread,id));
    """)
    if args.action == "track":
        with db:
            db.execute("BEGIN IMMEDIATE")
            sync(db, str(UUID(os.environ["CODEX_THREAD_ID"])), args.category)
    else:
        for (thread,) in db.execute("SELECT thread FROM logs").fetchall():
            try:
                with db:
                    db.execute("BEGIN IMMEDIATE")
                    sync(db, thread)
            except (OSError, ValueError, KeyError) as error:
                print("Incomplete refresh:", thread, type(error).__name__)
    removed = prune(db, datetime.now().astimezone())
    if removed:
        print("Expired completed turns", removed)
    if args.action == "report":
        if args.days > 30:
            print("Retention is 30 days. Older turns may be unavailable.")
        report(db, args.days, args.project, args.top)
    db.close()


if __name__ == "__main__":
    main()
