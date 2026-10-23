# Architecture input

Use `project-architecture-v1` for a curated developer architecture diagram. Exact class names and typed edges are the content; descriptions and source evidence accompany selection. This is not a flowchart, class diagram, sequence diagram or visual index export.

## Schema shape

```text
schema: "project-architecture-v1"
title, subtitle: string
canvas: {width, height}
groups: [{id, label, x, y, width, height}]
nodes: [{id, label, role, group, x, y, width, height,
         description, members: [exact class names], refs}]
edges: [{id, from: nodeId, to: nodeId, kind, label, description,
         points: [[x,y], ...], label_x, label_y, refs}]
notes: [string]
```

`role` is `ui`, `state`, `service`, `repository`, `database`, `bridge`, `model` or `other`; it chooses presentation color only. `kind` is `dependency`, `call`, `observe`, `inheritance`, `inject`, `data` or `navigation`. Define edge direction by its meaning, not by which direction looks tidy. For example, an observing Fragment points to its ViewModel, while an explicit state-data edge may point in the opposite direction.

All coordinates are finite numbers within the canvas. A node fits inside its declared group below its title. Distinct node rectangles must not overlap. Edges use explicit orthogonal polylines beginning/ending on the correct node boundaries. Reserve empty routing corridors and space for actual labels; do not run lines through node interiors. Labels use middle text anchoring at `label_x`, baseline `label_y`; budget roughly `6.5 * label.length + 12` pixels wide and 20 pixels high. Validation catches topology and route failures, but visual inspection is still needed for label-to-label and edge-to-edge composition.

Class names should fit the authored card dimensions: allow a header plus all visible member rows. Enlarge or group sensibly; do not truncate the exact identity silently. The SVG preserves authored geometry and order. The initial camera fits the whole map into the viewport; use cursor-centered zoom, module focus, node focus and the hover inspector for detail. Review names at a useful focus scale instead of cramming additional classes into a huge canvas.

## Source references

Every node and edge needs nonempty `refs`, using either exact V4 names or verified relative source ranges:

```json
{"platform": "android_native", "qualified_name": "example.EditorViewModel.update"}
```

```json
{"platform": "flutter", "file": "lib/editor.dart", "start_line": 20, "end_line": 48}
```

Single-platform projects may omit platform; mixed projects must specify it. Resolve names through the V4 snapshot. The compiler attaches relative source paths/ranges and freshness to the diagram. File references must exist inside the project and line ranges must fit. Overloads remain multiple source references; do not claim a specific dispatched implementation without evidence.

Reference existence does not prove architectural semantics. Inspect the actual declaration, delegate, constructor or call site when needed. Cite an inheritance declaration for inheritance, a state observer for observation and an injection/provider site for injection. Keep grouped abstractions explicit in descriptions and explain deliberately omitted internal details in notes.
