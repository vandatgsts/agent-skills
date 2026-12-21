---
name: fix-bug
description: Fixes bugs using the bug-memory-tracking skill together with code indexes and symbol indexes. Use when debugging crashes, regressions, callback issues, lifecycle bugs, ads/billing problems, MethodChannel issues, race conditions, or repeated errors.
---

# Diagnose and fix bugs

Use [bug-memory-tracking](../bug-memory/SKILL.md) before diagnosis or fixes.

Follow the global planning and retrieval rules. Use [symbol-indexing](../symbol-indexing/SKILL.md) with its relevant platform reference for indexed app work. Open the other platform only for a traced dependency.

## Investigation

- Follow the bug-memory skill's scoped search before diagnosing. Reuse its matches and inspect only the relevant shards. Check symptoms, affected symbols, regressions and failed attempts. Reuse verified causes only when evidence agrees.
- For a new bug, create `.ai/bugs/<feature>/BUG-<id>.json` and lightweight entries in both indexes. Start OPEN or INVESTIGATING. Record redacted evidence, reproduction, affected files and symbols, hypothesis and related bugs.
- Before changing a runtime bug, verify the current build or source fingerprint. If unavailable, continue independent static diagnosis and state the gap. Follow global runtime inspection rules for visual defects.
- Trace relevant callers, lifecycle, asynchronous state, cancellation, callback registration, dispatch and delivery. Check Flutter navigation, GetX/Rx and rebuilds where used. Check Android context retention, threading and SDK callback cleanup where relevant. For bridges trace channel, arguments, native handler, result or event, and resulting Flutter state.
- Explain the supported cause and regression risks. After two failed attempts, reassess evidence and environment before another patch.

## Verification and record

If regression coverage is unclear for Dart or Android, use the [test selector](../symbol-indexing/scripts/select_tests.py) with the affected paths. Inspect the suggested test's assertions against the original failure. Add a focused case if a meaningful gap remains.

Check the original reproduction and affected regressions. Update the shard, both summaries and relevant links per bug-memory-tracking. Run its scoped check once for each changed ID or one complete check for a batch. Report status and remaining evidence needed.

## Finish

Batch stable changes by platform per `symbol-indexing`. Apply the global test and completion rules. Keep checks focused and distinguish source edits, test results and device evidence.
