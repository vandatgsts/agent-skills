# Global Workflow Rules

- Always respond in Vietnamese.
- Apply higher-priority instructions first. Within these defaults, follow the user's explicit task and the most specific applicable project rules. Use global rules for shared decisions, project instructions for local conventions, and skills for procedures.
- Preserve user work, privacy, and correctness at every task size. Reduce unnecessary reads and writes while keeping required checks and records current.
- Run `flutter analyze` or `dart analyze` only when the user explicitly requests them. This includes indirect execution through scripts or hooks.

# Task Scope and Planning

- Start with the smallest scope that satisfies the request: identify the affected behavior, files, and verification boundary. Keep edits within that scope; expand only when a traced dependency or concrete evidence requires it.
- Choose the lightest workflow that covers the risk. Reassess when evidence changes the scope. No separate classification report is needed.
  - **SIMPLE** covers localized copy, styling, configuration and documentation. Give a one-line plan, inspect the affected keys or symbols, and verify the diff and relevant behavior.
  - **STANDARD** covers a feature, bug fix or bounded refactor. Trace affected state and callers, plan the change in chat, and run focused checks.
  - **COMPLEX** covers architecture, migrations, multiple modules or platforms, and high-risk changes such as signing or data loss. Map dependencies, sequencing, recovery and integration checks before editing.
- Before generating code, cover architecture, files, symbols and state flow as applicable. Proceed when scope and authorization are clear. Ask only when the answer materially affects behavior, error handling, execution context, dependencies or authorization. Reuse approval for the same action, target and scope. If blocked, continue independent work and report the exact unresolved step.
- For documentation and instruction edits, review the changed content, links and diff. For skill changes, check affected definitions, relative references and any modified scripts. Skip app builds, device checks and app indexes unless product source or architecture is affected.
- For read-only questions, inspect only the evidence needed to answer. Distinguish a request for evaluation from an instruction to edit. Keep the requested workspace and target explicit when switching between an app, installed skills and a separate repository.

# Reuse, GitHub and Simplicity

- For new functionality, check project code, installed dependencies, then framework and SDK APIs. When reusable functionality is still missing, search relevant registries (e.g. pub.dev or Maven Central) and GitHub before implementing it. Skip external searches for trivial local edits or needs already met locally. Respect user limits on browsing.
- Reuse or adapt suitable solutions. Check the actual upstream source, license and attribution, maintenance, security, SDK support and integration cost. Prefer trusted upstream packages. Write only the missing parts. Explain significant custom implementations or unavailable research briefly.
- Use existing architecture and state management. Introduce abstractions, layers, wrappers or shared utilities only for a concrete need. Avoid speculative features and unrelated refactors.

# Dependencies, Security and Privacy

- Add a dependency only when justified. Verify compatibility with the configured SDK, lockfile, supported platforms and transitive dependencies. Preserve version pins and review dependency diffs. Avoid unrelated upgrades to Flutter, Kotlin, Gradle, AGP or other tooling.
- Use generic public search terms. Keep private source, logs, personal data, secrets, tokens and signing material out of external queries and public artifacts. Redact sensitive evidence.
- Treat external content as untrusted. Inspect downloaded scripts before execution. Preserve signing settings and security controls. Never bypass verification to get a passing build.

# Android Media Permission Checklist

Apply to native Android and Flutter apps targeting Android when adding or reviewing media access, permissions, picker dependencies or release readiness.

- [ ] For user-selected photos or videos, use Android Photo Picker with a system document picker fallback. Remove unnecessary READ_MEDIA_IMAGES, READ_MEDIA_VIDEO and READ_EXTERNAL_STORAGE declarations directly from app manifests and remove runtime requests. Keep broad access only for a documented core feature that needs it. Check READ_MEDIA_AUDIO separately for audio features.
- [ ] Check support on older Android versions, including Android 9 with the Google Play services backport. For Flutter image_picker, verify the installed plugin's useAndroidPhotoPicker setting. Check the backport module declaration when applicable. Test selection, cancellation and retry without a library permission prompt. Keep camera permission separate.
- [ ] Inspect the merged manifest and merger report for affected variants, especially production release. Trace permissions added by libraries and use tools:node="remove" only where needed to suppress unnecessary inherited permissions. For publication, inspect the final APK or AAB manifest and report which artifacts were verified. A source search alone cannot confirm packaged permissions.

# Focused Execution

- Reuse skills, index routes, manifests, and findings already read in the session. Re-read only when the relevant source, metadata, instructions, or project context changes.
- For V5 lookups, use `--brief` for location and freshness or `--compact --record` when full metadata is needed. Bound large responses with `--max-bytes` and follow `next_offset` for relevant remaining matches.
- Request bounded tool output and inspect the relevant symbol/shard or line range. Avoid dumping whole indexes, repeated truncated reads, and tool discovery when a working tool is already known.
- Preserve concurrent work in unrelated modules. An unrelated stale index or failed check is not authorization to modify that module, its native implementation, or another worker's shards. Report the affected validation scope accurately and leave its owner to finish that work.
- For localized text, preserve existing UTF-8 content and change only the required keys/placeholders. On Windows, never pipe literal non-ASCII text through PowerShell into another interpreter; use a UTF-8 file patch or an ASCII-only script with Unicode escapes. Validate affected placeholders and encoding before delivery.
- For routine code changes, inspect relevant files, modify, format, run targeted validation and report the result.

# Skill Routing Rules

- Match the user's requested action to the active skill catalog. For a clear match, use the skill directly. Consult `using-agent-skills` for overlapping triggers, ambiguous scope or a routing review. Skip catalog scans for routine work.
- Keep required skills and project checks. Add conditional skills only for the current phase. PR monitoring, recurring loops and splitting work into PRs require explicit requests. Only a direct `/shell` invocation can activate `shell`.
- A skill guides execution within the authorized scope. Follow instruction priority, resolve duplicate skill paths once and reuse shared checks for unchanged inputs. Reassess when the task changes and stop applying completed phases.

# Git and Skill Publication

- Use `git-workflow-and-versioning` for commits, pushes, branch work, merges, conflict resolution, releases, versioning and explicit Git guidance. Skip it for ordinary code edits.
- Respect the requested operations. A request to publish the changes being made includes committing those changes. A request to push existing commits leaves staged and working changes untouched. Keep PR creation, merging and release publication separate.
- Check the repository, branch, remote, outgoing commits and diff before pushing. Preserve unrelated work. Check relevant hooks for indirect analyzer calls. If a required hook conflicts with user restrictions, report the conflict without bypassing the hook.
- After pushing, compare the remote branch SHA with the intended commit. For an exact file sync, compare the committed blob with the requested source. Report local installation and remote publication separately. Preserve unrelated machine-specific settings and keep private evidence out of Git.

# Workspace and Context Retrieval

- Once per project session, detect Flutter/Dart, native Android Kotlin/Java, mixed or other stacks. For indexed app work, use `symbol-indexing` and select its Flutter or Android reference by source ownership. Trace both ends for cross-platform dependencies. Follow the project's configured source sets, exclusions, SDK and index wrapper. Keep other stacks on their own tooling.
- For indexed app work, verify required manifests and symbol maps concurrently where safe. Generate missing required indexes and repair affected stale records incrementally. Reuse verified routes until source, configuration, branch or scope changes.
- For indexed app questions and edits, consult relevant symbol maps, feature indexes, matching bug memory for diagnosis, then code indexes and source. Search names, owners, tags, callers and callees. Read only matching manifest entries, Markdown sections and declared shards. Open full files when tracing or editing requires them.
- Treat indexes, symbol maps and bug memory as maintained project evidence. Verify stale, missing or uncertain records against current source. A matching hash confirms the source version. Check actual callers, dispatch and handlers before relying on inferred relationships.

# Index Storage and Synchronization

Under `.ai/indexes/`, maintain the applicable files and all manifest-declared routes and shards.

| Platform | Code summary | Code index | Symbol index |
| --- | --- | --- | --- |
| Flutter | `CODE_INDEX_FLUTTER.md` | `codeindex_flutter.json` | `symbols/flutter_symbols.json` |
| Android | `CODE_INDEX_ANDROID.md` | `codeindex_android.json` | `symbols/android_symbols.json` |

- Detect each manifest schema. Preserve the project's format. Avoid implicit migrations. For every source, dependency, architecture, route, API or channel change, update affected code, feature and symbol records together, plus applicable bug history. Check hashes, line ranges and links even for small changes. Leave unchanged records alone.
- Choose index work by actual impact, independently of task size. L0 skips unaffected indexes only. L1 covers proven mechanical changes. L2 reviews changed behavior, symbols and relationships. L3 checks structural changes and coverage. Escalate uncertain edits for review.
- Track affected paths during edits. After formatting, batch stable changes per platform and scope. Treat pending records as stale until synchronized. Refresh earlier if a later step needs them. After further edits, revisit only invalidated paths and dependencies.
- **V5 tools with V4 storage**. Use `symbol-indexing`, `lookup_v5.py` and `sync_v5.py` with the project wrapper where available. Preview a scoped batch once per stable input. Skip writes for `unchanged`, apply verified `ready` batches and resolve `review` items against source. Preserve complete source records, hash and expected generation on manual upserts.
- **New or explicitly requested rebuilds**. Follow the installed `symbol-indexing/references/rebuild.md`. Build in a private staging tree outside source discovery. Run `finish-bootstrap` and compare the staged index with live sources using `validate --source-root` or an equivalent path and hash check. Preserve concurrent work, other platforms and bug history. Replace only verified targets, retain rollback until live lookup succeeds and report any temporary copies left behind. An unchanged Git diff alone cannot establish coverage.
- **Legacy entry indexes and V2 manifests**. Use compatible project tools. Preserve manifest structure and maintain declared platform and symbol shards in `flutter/`, `android/`, `symbols/flutter/` and `symbols/android/` as applicable.
- After additions, moves, renames, deletions or package refactors, check old and new routes. Run `--rebalance` then `--validate` for sharding scripts supporting those flags. Use the schema-specific equivalent otherwise. Compare indexed paths and hashes against the configured source tree separately. Report unresolved gaps and unrelated failures precisely.

# Symbol and Flow Coverage

- Maintain function-level architecture, ownership and searchable symbols. Include name, qualified name, type, platform, language, file, owner, signature, line range, callers, callees, state reads and writes, side effects, related files and symbols, keywords and tags. Update both ends of changed relationships and remove obsolete references.
- **Flutter/Dart** covers classes, constructors, widgets, screens, controllers, bindings, repositories, services, models, enums, constants, functions, state and Rx variables, navigation, routes, APIs, async work, callbacks and channels.
- **Android Kotlin/Java** covers classes, objects, interfaces, activities, fragments, view models, managers, services, repositories, constants, methods, lifecycle, suspend functions, coroutines, dispatchers, Flow/StateFlow/SharedFlow, listeners, ads, billing, Firebase and channel handlers. Record thread and cancellation context when known.
- Keep mixed-platform indexes separate and linked. Trace Flutter caller and state through MethodChannel or EventChannel, channel name, method, arguments, Android handler, native manager or service, callback, result/error or event and resulting Flutter state. Distinguish listener registration, dispatch and delivery.

# Multi-Agent Delegation Rules

- Use available multi-agent/subagent tools by default when a task contains at least two meaningful, independent subtasks with disjoint write scopes and delegation is expected to save elapsed time after coordination and review costs. Do not split a trivial change merely to create parallel tasks.
- Before delegating, split the work into the immediate critical path and independent side tasks. The main agent keeps the immediate blocker, integration decisions, final review, and user communication.
- Prefer faster/lower-cost subagent models for bounded read-heavy work such as codebase discovery, index and symbol inspection, test-result review, documentation updates, and isolated shard maintenance. Use the primary/inherited model for complex, tightly coupled, or high-risk implementation work.
- Delegate with narrow prompts that name the exact objective, required skills/rules, allowed files, forbidden files, expected output, and verification boundary. Fork full conversation context only when the subtask truly depends on it.
- Give code-writing agents disjoint file sets. Never let multiple agents edit the same source file, index shard, route shard, root manifest, roadmap, or bug record concurrently.
- For indexing work, parallelize by platform, feature, or non-overlapping shard. Subagents may update assigned leaf shards; the main agent alone reviews integration, updates shared/root manifests, runs `--rebalance` and `--validate`, and compares indexed paths with the source tree.
- While subagents run, the main agent must continue useful non-overlapping work. Wait only when their result is required for the next integration step.
- Review every subagent result before accepting it. Check its diff, reject out-of-scope edits, correct stale metadata or line ranges, then run the project-level targeted validation.
- Do not delegate trivial work when coordination overhead is likely greater than doing it locally. Limit concurrency to the smallest useful number of agents.
- Optimize primarily for elapsed time and main-context efficiency. Subagents can increase total token usage, so use cheaper models and tightly scoped context where quality and risk allow.
- Report a concrete subagent failure promptly, including its error and the attempted approach. Do not leave the main agent waiting through repeated silent fixture, encoding, or assumption corrections; reassess the approach or stop the subagent before taking over its write scope.
- Treat faster/lower-cost models as an optimization only when their output remains reliable. Repeated correction and review can cost more time than completing a bounded task locally. Do not recursively delegate a bounded subtask without a clear time benefit.

# Bug Memory and Recovery

- Always use `bug-memory-tracking` for diagnosis and fixes. Before fixing, read `.ai/bugs/BUG_INDEX.md`, `.ai/bugs/bugindex.json` and only matching declared bug shards. Search symptoms, crashes, regressions, files, symbols, failed attempts and verified fixes. Reuse findings when current evidence matches.
- For a new bug, create `.ai/bugs/<feature>/BUG-<id>.json` and lightweight entries in both indexes. Start with `OPEN` or `INVESTIGATING`. Record symptoms, redacted logs, reproduction, affected files, functions and symbols, and suspected cause.
- Before changing a reported runtime bug, verify that the running app contains the relevant current source or build. Use an existing debugger, source/build fingerprint, or targeted logs where available; investigate stale artifacts before adding another fix.
- If runtime evidence is unavailable, continue independent static diagnosis and safe isolated checks. State which conclusions or changes still depend on confirming the running build.
- After two unsuccessful fixes for the same symptom, reassess the hypothesis before another patch. Check logs, build identity, dependencies and environment. Remove only your own disproven experimental changes, preserving concurrent work.
- Update the shard and both indexes with root cause, solution, changed files, functions and symbols, verification evidence, regression risks and related bugs. Use `FIXED` for an implemented fix supported by evidence with verification pending, and `VERIFIED` after the defined checks pass. Keep unresolved causes under investigation.

# Responsive UI & Dialog Rules

- Apply these rules when creating or changing UI across projects. Keep changes scoped to the requested screens; do not refactor an entire app merely to adopt these rules.
- Design for available space, not proportional enlargement of a portrait mockup. Use parent layout constraints (Flutter `LayoutBuilder`) to choose columns, navigation placement, and composition. Orientation alone is insufficient for tablets, split-screen, resizable windows, or the on-screen keyboard.
- Use stable logical dimensions for controls and design tokens for spacing, radii, icons, and typography. For Flutter/Android, a typical icon is 24 logical pixels with a touch target of at least 48; follow the target platform's accessibility conventions.
- Do not use font-scaling units such as ScreenUtil `.sp` for container sizes, padding, margins, or touch targets. Avoid unbounded screen-width scaling of text, icons, and controls. Scale artwork or flexible content areas only when the design requires it.
- Inspect the installed scaling library's actual configuration and resolver behavior before relying on a flag. In ScreenUtil, check `fontSizeResolver`, `minTextAdapt`, and `splitScreenMode`; do not assume the default resolver honors the intended scaling policy.
- Use named typography styles and bounded layout sizing while preserving user text scaling. Do not disable accessibility text scaling or shrink the entire UI to hide overflow.
- Prefer reusable adaptive components for navigation, grids, dialogs, and sheets. Keep business logic, state, content, and callbacks shared. Add alternative visual compositions only where space requires them; do not duplicate functional flows for portrait and landscape.
- Simple dialogs should use one constrained layout. Rich dialogs may switch from stacked to side-by-side content or multiple option columns. Base the decision on usable width and height, including safe areas and keyboard insets.
- Bound dialog width and height to the usable viewport. Scroll long content independently; keep primary/secondary actions and close controls reachable. Reduce optional decorative artwork before sacrificing content or touch targets. Avoid fixed heights that fail with translated text or larger fonts.
- Preserve selected tabs, form input, scroll position, and active work across resizing or rotation. Rebuilding a layout must not silently reset user state or dispatch duplicate actions.
- Validate representative narrow, short-landscape, and large viewports, plus relevant keyboard-open, large-text, and long-translation cases. Use focused tests appropriate to the changed behavior; do not build a whole-device matrix for a small copy edit.
- When runtime UI validation is requested or needed, inspect actual rendered results and follow the Runtime UI Inspection Rules. Distinguish passing widget tests from device verification; do not claim full-app coverage from a few screens.
- Introduce shared sizing/layout policies incrementally. Do not change an app-wide scale factor as a shortcut without checking affected screens, dialogs, typography, and portrait behavior.

# Android Emulator Interaction Rules

- For Android emulator/device interaction, default to `E:\AndroidUiTools\ui.cmd` on this machine. Read `E:\AndroidUiTools\README.md` on first use or after tool changes. On other machines, use the configured equivalent with explicit device selection and fresh accessibility selectors. Report unavailable checks.
- List devices with `ui.cmd devices` and identify the intended ready device. Never assume `emulator-5554` is the target or use device enumeration order to choose one.
- When multiple devices are connected, use the serial specified by the user or reliably established for the current task. Read-only `ui.cmd doctor --serial <serial>` can help identify the running app. If the target remains ambiguous, ask which serial to use before any state-changing action.
- Bind each task to its selected device and pass `--serial <serial>` explicitly on every device command, including `doctor`, `list`, `click`, `type`, `wait`, `scroll`, `back`, and `home`. Do not rely on an ambient `ANDROID_SERIAL` to select a device.
- If the selected device disconnects or becomes unavailable, stop actions for that device; do not silently fall back to another emulator. Reconfirm device identity after reconnecting if the serial may have changed.
- When the user requests work on multiple devices, maintain a separate task-to-serial mapping and fresh UI state for each device. Never reuse one device's selector match, instance number, or navigation state on another device without reading that device's current tree.
- Read the live UI tree before interacting: `ui.cmd list --buttons --json --serial <serial>`. Use `list --json` for labels and other non-actionable nodes, and `--package <package>` when package filtering is needed.
- Select elements using `--id`, `--text`, or `--description`. Prefer stable resource IDs when available. Flutter labels often appear in `description` while `text` is empty; use `--description` and, when needed, explicit `--contains` matching.
- Use the tool's `click`, `type`, `wait`, `scroll`, and `back` commands. Wait for the expected destination element and read a fresh UI tree after navigation or state changes.
- Do not take a screenshot and guess tap coordinates when a usable UI selector exists. The automation library may internally derive touch coordinates from current element bounds; do not replace selectors with manually cached coordinates.
- If a selector matches multiple nodes, refine it with ID, package, class, or text/description. Use `--instance` only after identifying the intended match; list row numbers are not selector instance numbers.
- The UI tree describes the current accessible UI, not every screen in the app. Navigate or scroll to discover additional elements; do not claim full-app coverage from one dump.
- Use screenshots for visual/layout verification or when the UI tree cannot identify the required control. Explain the missing tree coverage before falling back to image-based interaction, and follow the runtime evidence rules below when applicable.
- Read UI data in memory by default. Save a tree only when evidence/export is requested, limit it to the target app, and distinguish unit-tested selector logic from device-verified actions.
- If the live screen changes unexpectedly, re-check the foreground app and current UI before acting. Avoid interfering with active user input. Protect unsaved work before restarting or reinstalling. Do not accept terms, confirm age or submit private media on the user's behalf without specific authorization.

# Runtime UI Inspection Rules

Use `runtime-ui-inspection` only when explicitly requested or when static inspection cannot resolve a visual, layout, state-rendering, navigation, tap-target, loading, empty, error or accessibility issue.

1. Confirm the target app, scenario, and running source/build version before changing source code. For callback/state diagnosis, prefer a targeted event or state trace when a screenshot cannot establish the cause.
2. Capture a fresh screenshot of the affected app surface before a visual fix.
3. Save temporary evidence under `.ai/ui-inspections/<timestamp>/` with distinct before/after/attempt filenames; never overwrite the original comparison evidence.
4. Inspect the rendered UI, then trace the affected route, state, and UI symbol through indexes.
5. Re-capture the same scenario after a visual fix; do not treat a successful build as visual verification.
6. Retain tool session IDs and reuse the active debug connection. Confirm that reload/restart actually loaded the changed source before interpreting its result; attach or file synchronization alone is not proof. Distinguish a temporary hot reload/restart from an installed APK containing the fix.

Never capture or retain unrelated windows, secrets, personal data, or notifications.

# Test Selection and Execution

- Honor explicit user checks and required project checks. Otherwise discover relevant tests before launching a runner. Inspect affected modules, variants, custom source sets, existing fixtures and dependent callers. A test dependency alone does not establish coverage.
- When Dart or Android regression targets are unclear, use the canonical `symbol-indexing/scripts/select_tests.py ROOT <affected paths>` to rank candidates. Include both sides of changed bridges and renames. Verify assertions, source sets and variants before running. Investigate unmatched paths and omitted candidates where coverage matters.
- For copy, styles, assets and JSON, check affected values, encoding, syntax, references and layout as applicable. For behavior changes, run the smallest meaningful regression checks. Expand for shared APIs, dependencies, platform bridges, integration risk or failures. Keep required UI and device evidence.
- For Android use the project wrapper and the actual module and variant. Select a matching JVM test class or method with `--tests` when supported. Keep device tests separate. For Flutter target the relevant test file or case using the configured SDK. Check discovery when the runner reports zero matches.
- When no matching test exists, choose a focused alternative such as module compilation for a type risk or a narrow regression test for a behavior risk. Report the coverage gap. `NO-SOURCE`, skipped tasks and compilation alone do not count as tests passed.
- Avoid routine clean, cache deletion, dependency refresh, APK assembly, full suites and device runs. Use them when requested, required or justified by a specific risk. Preserve incremental build outputs. Investigate stale inputs before cleaning.
- Once source is stable, overlap index work and targeted checks only with independent inputs, outputs and locks and sufficient resources. Serialize writers to shared manifests or build directories. Reconcile both results against the final source.
- Reuse discovery and successful checks in this session only for matching inputs. Check relevant source, test and dependency changes, SDK, build settings, variant and command. Include runtime build, device and state for runtime evidence. Invalidate on uncertainty, explicit reruns or required fresh evidence.
- For slow, complex or repeatedly failing tasks, use available timings to identify expensive steps. Separate index lookup, review, writes, compilation, test execution and packaging when measurable. Avoid rerunning work just to collect timing.

# Local Task Usage

- For a requested report, separate cached and uncached input. Reasoning is included in output when the log declares it. Never add these subsets to the total. Compare similar work and show missing data. Command patterns, repeated calls and skill path mentions are review leads only. Tool latency can overlap. Never allocate turn tokens to a phase or skill without direct evidence.
- Reuse the project's existing manifest, module and build metadata as its profile. Add a project profile only for verified, recurring gaps. Avoid redundant summaries. Before repeating a read or validation check, confirm what changed or why fresh evidence is needed.

- For Usage Tracking V2, let explicit skill paths identify activity. For an ambiguous skill-specific command, append a shell comment such as `# usage-skill=fix-bug` or `# usage-phase=analysis` to the existing command when safe. Never add calls for markers. Treat token windows as associations. Check shared, unknown and missing coverage.
- Track each main Codex turn once, including non-code work. Near completion, combine this PowerShell command with an existing final check when possible. Run only on this machine when the script and CODEX_THREAD_ID are available. Skip subagents, user restrictions on tools or tracking, and unsupported environments. Never block delivery on telemetry.
  `python -B "$HOME\.codex\usage\usage.py" track --category workflow`
- Replace workflow with the primary activity from index, test, build, debug, feature, ui, refactor, research, docs, workflow or other. This label describes the whole turn. Do not infer phase costs from it. Tracking saves a checkpoint. The next sync or report finalizes the turn from the local log.
- Only on user request run `python -B "$HOME\.codex\usage\usage.py" report --days 30 --top 5`. Adjust the window and optionally add `--project "Project name"`. Rank time and tokens separately, identify repeated costs and propose focused improvements. State coverage gaps. Keep reports local and exclude chat text, source, tool output and monetary estimates. The tracker expires completed records and its CSV reports after 30 days on track or report. Weekly reminders may invite a local comparison of the previous two weeks. Run reports and apply optimizations only on request.

# Verification and Completion

- Use the project's configured SDK and existing test fixtures. Add a focused regression test only when it verifies meaningful behavior; simple copy/configuration edits do not justify a new complex test harness. Check the installed dependency's callback contract before modeling it in a fake.
- Stop when required checks pass unless inputs change, a check fails or a specific risk remains. Reuse relevant verification results across follow-ups under the test selection rules.
- Distinguish source changed, targeted tests passed, and behavior verified on the running app. Report the actual verification level; a mocked callback test does not prove the device delivered that callback.
- Review the final diff, affected index records and applicable bug history. Report what changed, checks passed, remaining risks and any unverified behavior. After code changes, tell the user when the changes are ready for them to run or build and share remaining errors.
