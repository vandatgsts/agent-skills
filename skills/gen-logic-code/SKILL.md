---
name: gen-logic-code
description: Generates or modifies business logic code. Use when implementing controllers, viewmodels, services, repositories, APIs, state management, navigation flow, MethodChannel logic, ads, billing, or feature behavior.
---

# Generate or modify business logic

Follow the global planning and retrieval rules. Use [symbol-indexing](../symbol-indexing/SKILL.md) with the relevant platform skill. Open the other platform only for a traced dependency.

## Behavior and ownership

- Locate existing controllers, services, repositories, callers and APIs before extending logic. Preserve contracts, error handling, storage, state ownership and navigation. Use `bug-memory-tracking` for diagnosis or fixes.
- For Flutter, keep business logic outside widgets. Trace relevant Rx reads and writes, asynchronous work, navigation and API or storage side effects.
- For Android, respect lifecycle ownership and coroutine context. Avoid unbounded GlobalScope work and Activity or Context leaks. Track cancellation, listener cleanup, SDK callbacks and side effects for ads, billing and Firebase where applicable.
- For MethodChannel or EventChannel changes, trace the Flutter caller, channel, method or event, arguments, native handler and manager, callback, result or error and Flutter state. Update links on both sides.
- Preserve complete per-source metadata including ownership, signature, callers, callees, state, side effects, thread context and related symbols. Follow changed dependencies only while relationships are affected.

## Finish

Batch stable changes by platform per `symbol-indexing`. Apply the global test and completion rules. Keep checks focused and distinguish source edits, test results and device evidence.
