---
name: planning-and-task-breakdown
description: Use for explicit planning requests, complex work with uncertain sequencing, estimating scope or coordinating independent delivery. Use a brief chat plan for straightforward edits.
---

# Planning and task breakdown

## Establish the outcome

Use the current request and active project decisions. Inspect only affected spec sections, symbols, tests and constraints. Reuse an existing plan when still valid. Identify the acceptance criteria, out-of-scope work and any decision that materially changes the solution.

For planning-only requests, produce a plan and leave implementation untouched. When implementation is requested, provide a proportional chat plan and proceed once clear. Create a separate planning artifact only when requested or genuinely required for coordination.

## Sequence the work

1. Map the affected architecture, paths, symbols, shared state and dependencies. Prioritize blockers and high-risk assumptions before expensive work.
2. Prefer independently useful, testable paths through the system. For example, finish account creation from input to persistence before tackling login. Extract shared prerequisites when a downstream step depends on them.
3. For each meaningful task, specify outcome, boundaries, dependencies, acceptance criteria and the smallest check that verifies the behavior. Include estimates only when useful, with assumptions and uncertainty. Split by risk, ownership and independent outcomes.
4. Identify checkpoints at contract changes, migrations, high-risk actions and integration boundaries. Include rollback or recovery steps for risky changes. Avoid unnecessary approval rounds or repeated full builds.
5. Parallelize only when allowed and worthwhile. Establish shared contracts first. Keep shared files, migrations, manifests and final review with one owner. Assign independent scopes and avoid concurrent writes to overlapping paths.

## Compact plan format

- Goal and constraints
- Architecture, state flow and key decisions
- Ordered tasks with touched paths, dependencies and checks
- Integration, recovery and any material open questions

Adapt detail to the request. Before proceeding, verify that every requested outcome has an owner and a check. Update only the affected steps if new evidence changes the plan.
