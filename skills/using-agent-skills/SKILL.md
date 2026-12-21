---
name: using-agent-skills
description: Select among available skills when the user asks about skill selection or a task has ambiguous skill coverage.
---

# Select a skill

Use the current session catalog and project instructions. Prefer the smallest set covering the request. Reuse verified instructions and follow forwarding links to the canonical skill once. Do not scan unrelated skill folders during ordinary work.

- For indexed mobile code, use `symbol-indexing` with the affected platform skill. Check both ends of a changed bridge.
- For diagnosis, use `bug-memory-tracking` and the applicable steps in `fix-bug`. Use `runtime-ui-inspection` when requested or when static evidence is insufficient for UI diagnosis.
- For implementation, match `gen-ui-code` or `gen-logic-code` to the affected layer. Keep shared planning, testing and completion rules in AGENTS.md.
- Use `babysit` for explicit PR monitoring and `loop` for other recurring checks in the active local session. Keep one monitoring loop per task.
- Use `split-to-prs` when asked to divide work into PRs and `git-workflow-and-versioning` for Git operations, including push-only requests. Check authorization separately for commits, pushes and opening PRs.
- For plugins and specialized work, verify the skill and required tools are available before relying on them. Follow explicit skill requests and report missing dependencies accurately.
