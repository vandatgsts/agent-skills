"""Local V2 report. Associations are observations, never token allocations."""
from collections import Counter, defaultdict
from statistics import median
from datetime import datetime, timedelta


CHECKS = {
    "repeated_reads": "Check file freshness before reading again.",
    "identical_results": "Check if a repeated command returned reusable output.",
    "repeated_checks": "Verify inputs and reuse matching checks.",
    "repeated_skill_reads": "Reuse skill guidance if unchanged.",
    "retry_after_error": "Review the failure before retrying.",
    "no_source_results": "Verify the source set and test discovery.",
    "assembly_calls": "Confirm packaging was needed.",
    "index_bytes": "Try scoped lookups and smaller pages.",
    "wait_ms": "Check agent dependencies and overlap independent work.",
}


def summary(batch):
    def measure(values):
        known = [v for v in values if v is not None]
        return f"{median(known):g}({len(known)})" if known else "missing"
    return (f"n={len(batch)} seconds={measure(r[4] for r in batch)} "
            f"tokens={measure(r[5] for r in batch)} "
            f"repeated_reads={measure(r[7].get('repeated_reads') for r in batch)}")


def comparisons(rows):
    """Rows arrive in start order. Keep rollbacks in separate batches."""
    cohorts = defaultdict(list)
    for r in rows:
        if r[6] != "task_complete":
            continue
        for skill, version in r[7].get("skill_versions", {}).items():
            if not version:
                continue
            batches = cohorts[r[1], r[2], skill]
            if not batches or batches[-1][0] != version:
                batches.append((version, []))
            batches[-1][1].append(r)
    pairs = []
    for key, batches in cohorts.items():
        for (old, before), (new, after) in zip(batches, batches[1:]):
            pairs.append((after[0][0], key, old, before, new, after))
    return sorted(pairs, key=lambda item: item[0], reverse=True)


def explain(rows, limit):
    skills = defaultdict(Counter)
    windows = Counter()
    issues = defaultdict(Counter)
    covered = versions = 0
    for r in rows:
        data = r[7]
        versions += any(data.get("skill_versions", {}).values())
        for name, activity in data.get("skill_activity", {}).items():
            skills[name].update({k: activity.get(k, 0) for k in ("calls", "paired", "ms", "bytes")})
        if data.get("windows"):
            covered += 1
        for delta, names, _ in data.get("windows", []):
            if len(names) == 1:
                skills[names[0]]["window_tokens"] += delta
                windows["single"] += delta
            else:
                windows["shared" if names else "unknown"] += delta

        values = {k: data.get(k, 0) for k in CHECKS}
        values["index_bytes"] = data.get("phase_bytes", {}).get("index", 0)
        values["wait_ms"] = data.get("phases", {}).get("wait", [0, 0, 0])[2]
        for key, value in values.items():
            # Screening thresholds per turn, never a finding of waste.
            if value >= {"index_bytes": 65536, "wait_ms": 10000}.get(key, 1):
                issues[key].update(turns=1, total=value)

    print("V2 turns", len(rows), "with windows", covered, "with skill versions", versions)
    print("Window token associations only, no attribution or addition to totals:",
          *(f"{k}={windows[k]}" for k in ("single", "shared", "unknown")))
    print("Skill activity by summed tool latency, overlaps possible")
    for name in sorted(skills, key=lambda n: (-skills[n]["ms"], n))[:limit]:
        s = skills[name]
        print(name, "paired/calls", f"{s['paired']}/{s['calls']}", "ms", s["ms"],
              "bytes", s["bytes"], "single-window tokens", s.get("window_tokens", "missing"))

    if issues:
        print("Review leads by affected turns (index >=64 KiB, wait >=10 s per turn)")
        for k in sorted(issues, key=lambda k: (-issues[k]["turns"], k))[:limit]:
            print(k, "turns", issues[k]["turns"], "sum", issues[k]["total"], CHECKS[k])

    pairs = comparisons(rows)
    if not pairs:
        print("No comparable completed turns across recorded skill versions.")
        return
    print("Latest observed changes, completed turn medians(known count).",
          "Task mix and concurrent changes can differ. No causal inference.")
    for _, key, old, before, new, after in pairs[:limit]:
        print(*key, old, summary(before), "->", new, summary(after))

def weekly(rows, limit, now):
    """Compare two adjacent rolling weeks in matching completed cohorts."""
    groups = defaultdict(lambda: [[], []])
    for row in rows:
        if row[6] != "task_complete":
            continue
        age = now - datetime.fromisoformat(row[0])
        if timedelta(0) <= age < timedelta(days=14):
            groups[row[1], row[2]][int(age < timedelta(days=7))].append(row)
    pairs = [(key, old, new) for key, (old, new) in groups.items() if old and new]
    print("Rolling weeks, matched groups", len(pairs), "of", len(groups),
          "previous -> recent, medians(known count). Check sample size and task mix.")
    for key, old, new in sorted(pairs, key=lambda item: -min(len(item[1]), len(item[2])))[:limit]:
        print(*key, summary(old), "->", summary(new))
