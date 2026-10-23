---
name: project-diagram-html
description: Build developer-facing architecture diagrams as offline HTML from V4 Flutter and Android indexes, with optional global screen-to-ad-key maps. Use for real modules/classes, state ownership, typed dependencies and advertising placements. Curated technical diagrams are the default; narrative explanations and raw symbol exploration are opt-in.
---

# Project Diagram HTML

The index is internal retrieval evidence. The deliverable is a concrete diagram a programmer can use to understand a codebase: real class/module names, boundaries and meaningful directed relationships. A card-based business explanation or a paginated symbol dump does not satisfy an architecture request.

## Choose the model

- **Overall architecture (default):** module and layer boundaries, cooperating real classes, state ownership and typed dependencies. Read [architecture-model.md](references/architecture-model.md) and [architecture-design.md](references/architecture-design.md). Render with `--architecture`.
- **Architecture with Ads:** when advertising placement mapping is requested, add `--ads` alongside `--architecture`. Read [ads-model.md](references/ads-model.md). Keep architecture as the default view; provide a global screen/key graph with selection in both directions.
- **Class/model, sequence or state diagram:** when explicitly requested, preserve its specific notation and semantics. Do not substitute the architecture canvas, a narrative journey or an exhaustive call graph. The current renderer implements architecture only; author or extend the relevant renderer within the authorized task before claiming another notation is supported.
- **Narrative explanation:** only when the user asks for a business-oriented walkthrough or explanatory page, read [reader-story.md](references/reader-story.md) and [visual-design.md](references/visual-design.md), then use `--story`.
- **Raw symbol browser:** only when explicitly requested, use `--explorer` for the existing feature/file/symbol browsing UI.

## Inspect evidence and author an architecture

Use V4 qualified/source routes first, then owning symbol/architecture shards and recorded flows. Follow the relevant platform/symbol indexing rules. Read source snippets to verify a relationship or ownership that the index does not establish. Do not dump all symbols into the agent context or make a file-tree diagram merely because the data is available.

Author `project-architecture-v1` JSON in a new timestamped folder under `.ai/diagrams/`. Show the actual repository architecture: modules, selected entry points, UI/state scope, repositories, execution engines and material external/framework dependencies. Keep exact names visible; group cooperating classes where the abstraction remains honest. Expose important members and source references on selection. Do not invent a clean architecture layer, backend, database or bridge that the project does not have.

Use typed, labeled edges with verified source references. Distinguish callers, consumers observing state, providers injecting dependencies, inheritance and data propagation. A class using a shared value is not evidence that the value owner directly calls that class. Keep dependency/call semantics separate from runtime ordering. If a relationship is inferred, qualify it and retain the supporting evidence.

Plan connected placement and orthogonal corridors together. Keep module boundaries correct, text readable, labels clear and the main architecture visible without pagination. Use a separate focused diagram for materially different detail; do not hide the overall structure behind dozens of filters. Source paths belong in the detail panel while real class names belong on the diagram.

## Render

Requires Python 3.10+ (standard library). Replace `<skill-dir>` with this skill's installed path:

```powershell
python "<skill-dir>/scripts/render_project.py" "<project-root>" --architecture "<artifact-folder>/architecture.json" --output "<artifact-folder>/project.html"
```

To include the Ads view, append `--ads "<artifact-folder>/ads.json"`. This option requires `--architecture`; it cannot be combined with the story or explorer modes. The renderer generates and embeds the architecture internally; never pass HTML through the Ads model.

The script resolves evidence against the current V4 snapshot, checks node/group geometry and orthogonal edge routes, then creates standalone HTML and a small receipt. It checks reference existence and geometry, not whether source citations prove the written semantics: review the meaning of every material relationship yourself.

The architecture opens in a full-viewport workspace without page scrolling. Fit the whole diagram first; support two-dimensional dragging, cursor-centered wheel zoom, double-click node focus and module focus buttons while preserving authored geometry and exact class names. Hover shows a nearby information panel; clicking pins it, with source references expandable in place. Escape or Close hides it; notes open in a separate popup.

Use staged entry, a node focus glow and short panel transitions. Separate directional flow overlays are limited to call, observe, data and navigation edges; they explain the declared direction, not measured execution. Provide motion toggle and replay, pause motion in hidden tabs, and disable it by default under reduced-motion preferences unless the user explicitly enables it. SVG export is a static copy of the full original canvas without animation overlays. See [architecture-design.md](references/architecture-design.md) for interaction and test details.

Use `--platform android` or `--platform flutter` to restrict a mixed project; default `all` reads available manifest pairs. Without `--output`, a new timestamped folder is used. Existing output is protected unless `--overwrite` is explicit. The HTML works offline from `file://` without the skill installed on the reader's machine.

The optional Ads view shows physical screens and resource keys as two connected sets. Selecting a key reveals all eligible screens; selecting a screen reveals its keys. Support search, filters and hover details. Read configuration from the project's actual variants, and distinguish disabled variants, blank IDs and unreferenced declarations. Eligibility is conditional; a configured placement is not proof that an ad displayed.

## Index and provenance rules

- Read paired V4 manifests and the layouts/routes they declare. Reject unsupported versions instead of silently converting indexes.
- The presentation model is not a replacement source index. Do not modify app code, index manifests/shards/routes or bug memory merely to draw a diagram.
- Resolve exact qualified names within their platform. Preserve overload ambiguity and static-analysis limitations; never portray candidate calls as measured runtime traces.
- Check source freshness. Mark affected elements when evidence is stale. Refresh using the appropriate indexing workflow only when authorized/necessary; otherwise state the material limitation.
- Preserve conditions, thread/state scope and boundaries that change how architecture should be understood. Do not infer sequential execution from layout or asynchronous execution from a method name.
- Source references are project-relative paths with indexed line ranges. Keep them available without invented editor links or runtime guarantees. Regenerate the diagram after relevant architecture changes.

For adapter fields or unsupported index records read [v4-mapping.md](references/v4-mapping.md). Missing V4 indexes require the matching platform indexing skill; report the prerequisite if unavailable.

## Verify and deliver

For helper-code changes run:

```powershell
python "<skill-dir>/scripts/test_render.py"
```

When Node.js 22+ and Chrome/Chromium/Edge are available, check the generated artifact:

```powershell
node "<skill-dir>/scripts/browser_check.mjs" "<output.html>" --screenshots "<review-directory>"
```

Inspect captures before claiming visual review. Review the architecture itself: a programmer must be able to identify module boundaries, principal classes, ownership and material dependencies. Look for edge/label collisions, misleading directions and a missing subsystem, not just a successful browser load.

Also check viewport fit, drag and wheel zoom, node/module focus, hover versus pinned panels, Escape/Close, source expansion and notes. Verify motion toggle/replay, hidden-tab pause and reduced-motion defaults; inspect static SVG export for complete original geometry and absence of flow overlays.

When Ads is included, check the architecture/Ads switch, selection in both directions, search/filter/hover and shared placements spanning several screens. Verify configuration badges against current variant resources and preserve runtime conditions in details. Do not infer coverage from a resource declaration or a manager class alone.

Both views provide an independent hover-details toggle, enabled initially. Turning it off suppresses pointer-opened details while click/keyboard selection still opens and pins information. Preserve this setting when switching views; test both disabled hover and explicit click.

Link the absolute HTML path in the final response, with only the main architectural conclusion and material limitations. Distinguish automated checks, source/semantic review and visual inspection. Never run Flutter/Dart analyzers merely to draw a diagram. Helper scripts outside the app source scope do not belong in platform indexes.
