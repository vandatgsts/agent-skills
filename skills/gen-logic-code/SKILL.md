---
name: gen-logic-code
description: Generates or modifies business logic code. Use when implementing controllers, viewmodels, services, repositories, APIs, state management, navigation flow, MethodChannel logic, ads, billing, or feature behavior.
---

# Generate or modify business logic

Use `symbol-indexing` for lookup and synchronization in indexed apps. Trace only the platforms involved in the flow.

## Behavior and ownership

- Locate existing controllers, services, repositories, callers and APIs before extending logic. Preserve contracts, error handling, storage, state ownership and navigation. Use `bug-memory-tracking` for diagnosis or fixes.
- For Flutter, keep business logic outside widgets. Trace relevant Rx reads and writes, asynchronous work, navigation and API or storage side effects.
- For Android, respect lifecycle ownership and coroutine context. Avoid unbounded GlobalScope work and Activity or Context leaks. Track cancellation, listener cleanup, SDK callbacks and side effects for ads, billing and Firebase where applicable.
- For MethodChannel or EventChannel changes, trace the Flutter caller, channel, method or event, arguments, native handler and manager, callback, result or error and Flutter state. Update links on both sides.
- When an API overlaps an ad or loading overlay, retain the failure until the active screen can present it once. Provide a localized fallback for empty errors and ignore late callbacks after cancellation or disposal.

## Finish

Test the affected success, failure and cancellation paths. For overlapping work, vary callback order and verify that retry starts only one request. Distinguish simulated callbacks from device observations.
