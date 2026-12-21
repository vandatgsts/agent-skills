"""Read-only retrieval and consistency checks for project bug memory."""
import argparse
import json
import math
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

PATTERNS = Path.home() / ".codex" / "GLOBAL_BUG_PATTERNS.md"
STATUSES = {"OPEN", "INVESTIGATING", "FIXED", "VERIFIED", "WONT_FIX", "REGRESSION"}
ID = re.compile(r"BUG-\d{4,}")
PAT = re.compile(r"(?m)^###\s+Pattern ID:\s*\x60?(PAT-[A-Z0-9-]+)")
STOP = set("the and for with when from this that app bug loi khi cua sau mot cac trong khong va".split())


def tokens(text):
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    text = unicodedata.normalize("NFD", text.casefold()).replace("\u0111", "d")
    clean = "".join(c for c in text if not unicodedata.combining(c))
    return set(re.findall("[a-z0-9]{2,}", clean)) - STOP


def flatten(value):
    if isinstance(value, list):
        return " ".join(map(flatten, value))
    return value if isinstance(value, str) else ""


def ranked(query, documents):
    terms = tokens(query)
    counts = Counter(t for _, words in documents for t in words)
    def weight(t):
        return 1 + math.log((1 + len(documents)) / (1 + counts[t]))
    def total(words):
        return sum(weight(t) for t in sorted(words))
    results = []
    for key, words in documents:
        common = words & terms
        if common:
            score = total(common) / math.sqrt(total(terms) * total(words))
            results.append((round(score, 4), key))
    return sorted(results, key=lambda item: (-item[0], item[1]))


def load_patterns(path):
    if not path.is_file():
        return {}
    text = path.read_text(encoding="utf-8-sig")
    parts = list(PAT.finditer(text))
    result = {}
    for i, match in enumerate(parts):
        key = match[1]
        if key in result:
            raise ValueError("duplicate pattern " + key)
        end = parts[i+1].start() if i+1 < len(parts) else len(text)
        body = re.split(r"(?m)^## ", text[match.end():end], maxsplit=1)[0]
        result[key] = (text.count("\n", 0, match.start()) + 1, tokens(key + " " + body))
    return result


def read_json(path):
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError("expected JSON object " + path.name)
    return data


def evidence(item):
    return any(item.get(k) for k in ("verification_result", "verification", "runtime_evidence", "evidence"))


class Catalog:
    def __init__(self, root, patterns=PATTERNS):
        self.base = root.resolve() / ".ai" / "bugs"
        self.base.resolve().relative_to(root.resolve())
        for filename in ("BUG_INDEX.md", "bugindex.json"):
            (self.base / filename).resolve().relative_to(self.base.resolve())
        self.rows, self.paths, self.loaded = {}, {}, {}
        self.errors, self.warnings = [], []
        self.patterns = load_patterns(patterns)
        self.lines = defaultdict(list)
        for line in (self.base / "BUG_INDEX.md").read_text(encoding="utf-8-sig").splitlines():
            cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
            if len(cells) >= 2:
                match = ID.search(cells[0])
                if match:
                    self.lines[match[0]].append((cells[1].strip().strip("*\x60 "), line))
        data = read_json(self.base / "bugindex.json")
        items = data.get("bugs")
        if not isinstance(items, list):
            raise ValueError("unrecognized bug manifest")
        self.legacy = not data.get("schema") and all(isinstance(r,dict) and not r.get("shard") for r in items)
        if not self.legacy and data.get("schema") != "bug-index-manifest-v2":
            raise ValueError("unknown schema, inspect manually")
        if self.legacy:
            self.warnings.append("legacy inline records, no migration")
        for row in items:
            key = row.get("id") if isinstance(row, dict) else None
            if not isinstance(key, str) or not ID.fullmatch(key):
                self.errors.append("malformed bug ID")
                continue
            if key in self.rows:
                self.errors.append(key + " duplicate ID")
                continue
            self.rows[key] = row
            if row.get("status") not in STATUSES:
                self.errors.append(key + " unknown status")
            if self.legacy:
                continue
            path = row.get("shard")
            if not isinstance(path, str):
                self.errors.append(key + " missing shard path")
                continue
            path = path.replace("\\", "/").removeprefix("./").removeprefix(".ai/bugs/")
            rel = Path(path)
            if (len(rel.parts) != 2 or rel.name != key + ".json" or rel.drive or rel.root
                    or ".." in rel.parts or ":" in path):
                self.errors.append(key + " invalid shard path")
                continue
            self.paths[key] = self.base / rel
        for key in self.lines.keys() - self.rows.keys():
            self.errors.append(key + " Markdown only")

    def detail(self, key):
        if self.legacy:
            return self.rows[key]
        if key not in self.loaded:
            if key not in self.paths:
                return {}
            path = self.paths[key]
            try:
                if path.resolve() != path or not path.is_file():
                    raise ValueError("unsafe or missing path")
                data = read_json(path)
                if data.get("id") != key:
                    raise ValueError("ID mismatch")
                self.loaded[key] = data
            except (OSError, ValueError, RuntimeError):
                self.errors.append(key + " unreadable, unsafe or mismatched shard")
                self.loaded[key] = {}
        return self.loaded[key]

    def check(self, keys=None):
        if not self.legacy and keys is None:
            for path in self.base.glob("*/BUG-*.json"):
                if self.paths.get(path.stem) != path:
                    self.errors.append(path.stem + " unlisted file")
        for key in self.rows if keys is None else keys:
            row = self.rows[key]
            lines = self.lines.get(key, [])
            if self.legacy and not lines:
                self.warnings.append(key + " legacy Markdown layout needs manual review")
            elif len(lines) != 1 or lines[0][0] != row.get("status"):
                self.errors.append(key + " Markdown row or status mismatch")
            if lines and key in self.paths:
                expected = self.paths[key].relative_to(self.base).as_posix()
                line = lines[0][1].replace("\\", "/")
                links = re.findall(r"\]\(<?([^)>]*BUG-\d+\.json)>?\)", line)
                paths = links or [cell.strip(" \x60<>") for cell in line.split("|")]
                if expected not in [x.removeprefix("./").removeprefix(".ai/bugs/") for x in paths]:
                    self.errors.append(key + " Markdown shard link mismatch")
            detail = self.detail(key)
            if not detail:
                continue
            for field in ("title", "status", "severity", "feature", "affected_symbols", "global_pattern"):
                if field in ("title","feature","severity","affected_symbols") and field not in row:
                    self.warnings.append(key + " missing " + field)
                a, b = row.get(field), detail.get(field)
                if field == "affected_symbols" and isinstance(a, list) and isinstance(b, list):
                    a, b = sorted(map(str,a)), sorted(map(str,b))
                if a != b:
                    self.errors.append(key + " mismatch " + field)
            pattern = detail.get("global_pattern")
            if pattern and pattern not in self.patterns:
                self.warnings.append(key + " unresolved pattern")
            for related in detail.get("related_bugs") or []:
                if isinstance(related,str) and related not in self.rows:
                    self.warnings.append(key + " unresolved related ID")
            if row.get("status") == "VERIFIED" and not evidence(detail):
                self.warnings.append(key + " review verification evidence")
            if row.get("status") in ("FIXED","VERIFIED") and not (detail.get("root_cause") and detail.get("fix")):
                self.warnings.append(key + " missing cause or fix")

    def search(self, args):
        query = args.query
        def terms(row):
            return " ".join(flatten(row.get(k)) for k in
                            ("title", "feature", "affected_symbols", "global_pattern", "affected_files", "symptoms"))
        if args.id:
            self.check([args.id])
            if any(e.startswith(args.id + " ") for e in self.errors):
                return dict(matches=[], verified_candidates=[], patterns=[])
            source = self.detail(args.id)
            if not source:
                raise ValueError("cannot read source record for comparison")
            query = terms(source)
        docs = []
        for key, row in self.rows.items():
            if key == args.id or (args.feature and row.get("feature") != args.feature):
                continue
            if args.verified and row.get("status") != "VERIFIED":
                continue
            detail = self.detail(key) if args.deep else row
            docs.append((key, tokens(terms(detail))))
        picks = ranked(query, docs)
        exact = query.strip().upper()
        if exact in self.rows and exact in dict(docs):
            picks = [(1, exact)]
        elif ID.fullmatch(exact) or exact in self.patterns:
            picks = []
        # Preserve relevance for diagnosis. Only verified candidates enter the solution list.
        solutions = []
        candidates = [(score, key) for score, key in picks if self.rows[key].get("status") == "VERIFIED"]
        selected = picks[:args.limit]
        ids = list(dict.fromkeys(key for _,key in selected + candidates[:args.limit]))
        self.check(ids)
        invalid = {error.split()[0] for error in self.errors}
        hits = []
        for score, key in selected:
            if key in invalid:
                continue
            row = self.rows[key]
            hits.append(dict(id=key, match=score, status=row.get("status"), title=str(row.get("title",""))[:160],
                             shard=row.get("shard")))
        for score, key in candidates[:args.limit]:
            if key in invalid:
                continue
            item = self.detail(key)
            if item.get("status") == "VERIFIED" and item.get("fix") and item.get("root_cause"):
                solutions.append(dict(id=key, match=score, evidence=evidence(item)))
        solutions.sort(key=lambda entry: (not entry["evidence"], -entry["match"]))
        patterns = ranked(query, [(k, v[1]) for k,v in self.patterns.items()])
        if args.id:
            linked = self.rows[args.id].get("global_pattern")
            if linked in self.patterns:
                patterns = [(1, linked)] + [(v,k) for v,k in patterns if k != linked]
        if exact in self.patterns:
            patterns = [(1, exact)]
        elif ID.fullmatch(exact):
            linked = self.rows.get(exact, {}).get("global_pattern")
            patterns = [(1, linked)] if linked in self.patterns else []
        return dict(matches=hits, verified_candidates=solutions, patterns=[
            dict(id=k,line=self.patterns[k][0],match=score) for score,k in patterns[:args.limit]])

    def stats(self, feature=None, limit=3):
        counts = defaultdict(Counter)
        regressions = []
        for row in self.rows.values():
            if feature and row.get("feature") != feature:
                continue
            counts[str(row.get("feature") or "unknown")][str(row.get("status"))] += 1
            if row.get("status") == "REGRESSION":
                regressions.append(row["id"])
        return dict(features=dict(sorted(counts.items(), key=lambda kv: (-kv[1]["REGRESSION"],kv[0]))),
                    regression_records=len(regressions), regression_ids=sorted(regressions)[:limit])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("action", choices=["search","check","stats"])
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--id")
    parser.add_argument("--feature")
    parser.add_argument("--verified", action="store_true")
    parser.add_argument("--deep", action="store_true", help="also search shard symptoms and file names")
    parser.add_argument("--limit", type=int, default=3)
    args = parser.parse_args()
    if not 1 <= args.limit <= 25:
        parser.error("limit must be 1..25")
    if args.action == "search" and not (args.query.strip() or args.id):
        parser.error("provide query or --id")
    try:
        db = Catalog(args.root)
        if args.id and args.id not in db.rows:
            raise ValueError("unknown bug ID")
        if args.action == "check":
            keys = [args.id] if args.id else None
            db.check(keys)
            result = {"checked": len(keys or db.rows), "patterns":len(db.patterns)}
        elif args.action == "stats":
            result = db.stats(args.feature, args.limit)
        else:
            result = db.search(args)
        result.update(errors=db.errors, warnings=db.warnings)
        print(json.dumps(result, ensure_ascii=False))
        return 2 if db.errors else 0
    except (ValueError, OSError, TypeError, RuntimeError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 1


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
