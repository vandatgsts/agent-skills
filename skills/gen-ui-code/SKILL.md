---
name: gen-ui-code
description: Generates or modifies UI code. Use when creating screens, widgets, layouts, components, visual states, navigation UI, loading/error UI, or Flutter/Android UI presentation code.
---

# Generate or modify UI

For indexed apps, use `symbol-indexing` to find and update the affected presentation symbols. Follow `gen-logic-code` when the underlying flow also changes.

## UI behavior

- Locate reusable components, design tokens, state owners, routes and callbacks. Preserve navigation, loading, empty and error states. Size layouts from available constraints and keep dialog actions reachable with large text or a keyboard. Use `adapt-legacy-ui` for existing screens that need responsive changes.
- For Flutter, keep business logic and API calls outside widgets. Bind to existing state conventions, including GetX/Rx where used. Preserve state across resizing and avoid duplicate actions.
- For Android, respect Activity, Fragment and ViewModel ownership. Keep listeners lifecycle-safe and avoid retaining Activity or Context.
- For reported defects use `bug-memory-tracking`. Use `runtime-ui-inspection` for requested device checks or unresolved rendering issues.
- Verify relevant viewport and accessibility cases proportionately. Keep simple copy checks focused on encoding, placeholders and layout risk.

## Finish

For screens that wait on an API, verify the failure message remains readable after loading closes, even if a full-screen ad covered the request. Check dismissal and retry without losing input. Report which checks ran on a device.
