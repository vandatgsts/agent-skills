---
name: git-workflow-and-versioning
description: Use for requested commits, pushes (including existing commits), branches, conflict resolution, merges, versioning, releases or Git workflow guidance. Skip routine code edits.
---

# Git workflow and versioning

## Establish scope

- Confirm the repository, checked-out branch, upstream, intended base and operation from the task and local state. Use bounded `git status --short --branch`, `git diff --stat` and `git diff --cached --stat`. Distinguish staged, unstaged, untracked and conflicted files.
- Respect existing user changes, including staged hunks. Isolate your own changes by named paths or hunks. If ownership is unclear, compare with the starting state and resolve material ambiguity before committing.
- Follow project conventions. For new work prefer short-lived focused branches from the intended base. For independent streams consider separate worktrees when branch or build isolation is useful. Check `git worktree list` and preserve uncommitted and untracked files before any cleanup.
- Perform only authorized operations. Keep local commit, push, PR, merge, tagging and release publication scopes distinct. Never discard user work or rewrite shared history as a recovery shortcut.

## Prepare and verify

1. Keep a commit focused on one independently reviewable change with its relevant tests and required generated records. Separate unrelated formatting and refactors. Split a large change by dependency and feature boundaries when appropriate.
2. Inspect the intended diff and filenames for unrelated changes, private evidence, credentials, signing keys, caches and build output. Avoid exposing secret values in logs. Follow project policy for tracked lockfiles, generated files and indexes.
3. Stage named paths or explicit hunks. Check `git diff --cached --check` and review the actual staged scope. Exclude previously staged unrelated work without altering the user's staging. If mixed hunks cannot be separated safely, preserve them and explain the conflict.
4. Run required project checks and focused validation for the staged behavior. Reuse applicable results. Respect analyzer restrictions, including indirect execution via hooks. Preserve repository verification controls and never bypass a failing hook.
5. Use the repository's message convention. Explain intent and relevant risk, such as `fix: prevent duplicate reward callbacks after rotation`. Verify the resulting commit and remaining changes. Report commit ID, checks, unresolved risks and publication status concisely.

## Special operations

- Before an authorized push, confirm the remote and target branch. Review all outgoing commits and their diff against the current remote tip or intended base for a new branch. Resolve unexpected scope or divergence before pushing. For a push-only request, leave staged and local edits untouched. Push only the intended ref and compare the remote branch SHA with the intended commit before reporting success.
- For conflicts, inspect both branches and the merge base. Preserve each side's intended behavior and regenerate derived records through the project workflow. Verify resolved paths and relevant tests. Avoid aborting a pre-existing user operation. Ask only if the intended result remains materially unclear.
- For versioning, identify the source of truth, target release line, latest relevant tags, package version, build number and changelog rules. Keep related version fields consistent. Verify the release diff and tag target before any authorized publication.
- For history investigation, start with path-scoped log, blame or pickaxe search. Use bisect only with a reliable reproduction and safe isolated checkout, recording the starting state and restoring only the session you started.
- For rollback, prefer an authorized revert of a specific published commit. For uncommitted edits remove only your own proven changes. Check worktree and index state afterward.
