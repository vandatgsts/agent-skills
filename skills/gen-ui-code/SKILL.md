---
name: gen-ui-code
description: Generates or modifies UI code. Use when creating screens, widgets, layouts, components, visual states, navigation UI, loading/error UI, or Flutter/Android UI presentation code.
---

# Generate or modify UI

Follow the global planning and retrieval rules. Use [symbol-indexing](../symbol-indexing/SKILL.md) with the relevant platform skill. Open the other platform only for a traced dependency.

## UI behavior

- Locate reusable components, design tokens, state owners, routes and callbacks. Preserve existing navigation and loading, empty and error states. Use the global responsive UI and dialog rules for affected screens.
- For Flutter, keep business logic and API calls outside widgets. Bind to existing state conventions, including GetX/Rx where used. Preserve state across resizing and avoid duplicate actions.
- For Android, respect Activity, Fragment and ViewModel ownership. Keep listeners lifecycle-safe and avoid retaining Activity or Context.
- Trace affected screen, widget, build method, adapter, lifecycle, listener, navigation and state relationships. Update both sides when a bridge changes. For reported defects use `bug-memory-tracking` and follow the global runtime evidence rules.
- Verify relevant viewport and accessibility cases proportionately. Keep simple copy checks focused on encoding, placeholders and layout risk.

## Finish

Batch stable changes by platform per `symbol-indexing`. Apply the global test and completion rules. Keep checks focused and distinguish source edits, test results and device evidence.
