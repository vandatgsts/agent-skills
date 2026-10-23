# Ads input and evidence

Use an optional `project-ads-v1` model with a curated architecture model. This adds a global screen/key graph to the same offline workspace; architecture remains the initial view. Author both JSON files as presentation artifacts under `.ai/diagrams/`, without changing app code or indexes merely to draw them.

```powershell
python "<skill-dir>/scripts/render_project.py" "<project-root>" --architecture "<artifact-folder>/architecture.json" --ads "<artifact-folder>/ads.json" --output "<artifact-folder>/project.html"
```

`--ads` requires `--architecture`. The renderer embeds its internally generated architecture; `architectureHtml` is not an input field. This mode is separate from `--story` and `--explorer`.

## Model

```text
schema: "project-ads-v1"
title: string
variants: {
  debug:   {enabled: boolean, resources: {resourceKey: actualValue}, source: "relative/resource.xml"},
  release: {enabled: boolean, resources: {resourceKey: actualValue}, source: "relative/resource.xml"}
}
placements: [{
  id: unique string,
  screen: declaration/coordination owner label,
  screens: [actual physical screen class names],
  event: trigger description,
  key: resource key,
  type: "Native" | "Native collapse" | "Native full-screen" | "Interstitial" | "App Open",
  condition: eligibility and lifecycle conditions,
  notes: template, sequencing and relevant limitations,
  sources: [{file: "relative/source", line: positive integer}]
}]
unusedKeys: [resourceKey]  # optional; declarations without evidenced placement use
```

Read `enabled`, resource values and their source paths from current project configuration, including relevant build/source-set overrides. Do not copy IDs, switches, timeouts or mappings from another project or a previous artifact. `resources` preserves actual values, including empty strings. A disabled variant, a blank placement ID and an unreferenced key are different facts; display them separately. SDK application IDs are configuration, not ad placements.

Every placement requires current source evidence. Each source file must exist inside the project after path/symlink resolution; each line must fit that file. Cite the trigger/call site and, where needed, its guard or template definition. An existing resource declaration alone does not prove placement use. Validation of paths and lines does not prove the semantics of the mapping.

## Derive the graph

Start with V4 qualified/source routes, owning shards and recorded flows to locate screen code, ad coordinators and native views. Then inspect current source snippets for guards, resource selection, actual native templates and navigation reachability. When an indexed flow or source hash is stale, current verified source decides the placement facts; document the discrepancy instead of silently treating the index description as current behavior.

- Put the physical screen identities in `screens`. Keep `screen` as the declaring/coordinating owner when that differs. A key called from an Activity or shared base class may serve several Fragment screens.
- For shared Back, resume or full-screen chains, enumerate the actual eligible screens from navigation and source guards. Preserve argument, page, back-stack and dialog conditions. Do not attach every screen merely because its Activity owns the helper.
- Preserve ad sequencing: preload/request does not prove display; a native follow-up may depend on an interstitial having actually shown. Record fail, skip and cancellation outcomes where they change which screen/key relationship is eligible.
- Resolve native templates from the view configuration and its implementation. A collapse native layout is not automatically an SDK banner; a full-screen native is not automatically an interstitial. Put precise template names in `notes` when `type` is broader.
- Keep declared-but-unused keys in `unusedKeys`. Do not invent a screen edge for an unused key or treat an SDK setup ID as a placement.

Build the bipartite graph from `screens` and `key`, grouping repeated uses of one key while retaining placement events, conditions and sources. Selecting a screen exposes all connected keys; selecting a key exposes all connected physical screens. Search/filter should narrow the global graph while keeping selected relationships understandable. Hover details explain trigger, type/template, variant state and conditions without requiring source inspection.

## Verify

Compare configured resource keys against evidenced placements and `unusedKeys`; account separately for setup-only resources. Review reverse selection using a shared key and a screen with several keys. Check variant disabled/blank states against the actual files. Check the source-specific runtime exclusions and conditional follow-up chains, then inspect the rendered global graph for edge/label collisions. Report source and visual checks separately from actual ad runtime verification.
