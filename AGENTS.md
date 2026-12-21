# Global Workflow Rules

- Always respond in Vietnamese.
- Indexes, symbol files, and bug memory files are part of the source of truth.
- Never leave them outdated after any code modification or generation.
- Do not run `flutter analyze` or `dart analyze` automatically after code changes.
- After finishing code changes, report completion so the user can run the app/build and send back any remaining errors.
- Run Flutter/Dart analyzers only when the user explicitly requests them.

---

# Workspace Initialization Rules

Whenever initializing a new workspace or starting a new session in a project:

1. Detect the project type:
   - Flutter/Dart
   - Native Android Kotlin/Java
   - Mixed Flutter + Native Android

2. Activate the appropriate indexing skills:
   - `flutter-code-indexing`
   - `android-kotlin-native-indexing`
   - `symbol-indexing`
   - `runtime-ui-inspection` only when runtime UI validation is explicitly requested or required to diagnose the issue

3. Verify independent manifests concurrently. Serialize writers to shared manifests. For documentation-only tasks, skip app index maintenance unless product architecture changes.

# V5 Index Workflow

Use the project wrapper and detect the schema per platform. V5 lookup and sync operate on V4 storage. For V4, follow [symbol-indexing](skills/symbol-indexing/SKILL.md) and the manifest layout. The V2 paths and rebalance flags below apply only to older compatible tools. Preserve other schemas unless rebuilding is authorized. For a rebuild, follow [staged validation](skills/symbol-indexing/references/rebuild.md) before replacing any live index.

---

# Pre-Generation & Planning Rules

Give a brief plan covering affected files, symbols, architecture and state flow as applicable. Ask only when material ambiguity about behavior, errors, execution context, dependencies or authorization would change the solution. Proceed when the scope is clear.

---

# Required Flutter Index Files

Maintain:
- `.ai/indexes/CODE_INDEX_FLUTTER.md`
- `.ai/indexes/codeindex_flutter.json` (entry index or v2 manifest)
- `.ai/indexes/symbols/flutter_symbols.json` (entry symbol index or v2 manifest)

When Flutter index files use a v2 manifest schema, also maintain the declared shards in:
- `.ai/indexes/flutter/*.json`
- `.ai/indexes/symbols/flutter/*.json`

---

# Required Android Native Index Files

Maintain:
- `.ai/indexes/CODE_INDEX_ANDROID.md`
- `.ai/indexes/codeindex_android.json` (entry index or v2 manifest)
- `.ai/indexes/symbols/android_symbols.json` (entry symbol index or v2 manifest)

When Android index files use a v2 manifest schema, also maintain the declared shards in:
- `.ai/indexes/android/*.json`
- `.ai/indexes/symbols/android/*.json`

---

# Mixed Flutter + Native Android Projects

For mixed projects:
- maintain Flutter and Android indexes separately
- maintain cross-platform symbol links
- track MethodChannel bridges between Flutter and native Android

---

# Continuous Indexing & Generation Rules

For every:
- code generation (newly generated files, boilerplate, or feature stubs)
- code modification
- architecture update
- refactor
- feature implementation
- dependency change
- function rename
- route change
- API change
- MethodChannel change

Synchronize the affected records together once source edits are stable. Include these records as applicable.
- code indexes (`.ai/indexes/CODE_INDEX_*.md` and `.ai/indexes/codeindex_*.json`)
- symbol indexes (`*_symbols.json`)
- related feature indexes
- bug memory (if applicable)

For v2 manifests, update affected shard content and preserve root manifests. After additions, moves, renames, or package refactors, run the platform sharding script with `--rebalance`, then `--validate`. Validation checks shard integrity only; compare indexed paths with the source tree after structural changes.

Never leave indexes or symbols outdated after completing a task or generating new code.
Prefer incremental updates over full regeneration.
Update only affected files/symbols when possible.

---

# Flutter Indexing Rules

When working with Flutter/Dart code:

Use:
- `flutter-code-indexing`

Maintain:
- `.ai/indexes/CODE_INDEX_FLUTTER.md`
- `.ai/indexes/codeindex_flutter.json`

Index at function-level including:
- widgets
- screens
- controllers
- bindings
- services
- repositories
- models
- routes
- API calls
- state variables
- Rx variables
- navigation flows
- MethodChannel calls
- async flows
- line ranges
- callers/callees
- side effects
- keywords
- tags

Avoid shallow file-only indexes.

---

# Android Native Indexing Rules

When working with native Android code:

Use:
- `android-kotlin-native-indexing`

Maintain:
- `.ai/indexes/CODE_INDEX_ANDROID.md`
- `.ai/indexes/codeindex_android.json`

Index at function-level including:
- Activities
- Fragments
- ViewModels
- Managers
- Services
- Repositories
- Coroutines
- Flow/StateFlow
- SharedFlow
- Ads/Billing callbacks
- Firebase integrations
- lifecycle methods
- MethodChannel handlers
- line ranges
- callers/callees
- side effects
- thread/coroutine context
- keywords
- tags

Avoid shallow file-only indexes.

---

# Symbol Indexing Rules

Always use:
- `symbol-indexing`
together with platform indexing skills.

---

# Required Symbol Files

Maintain:

Flutter:
- `.ai/indexes/symbols/flutter_symbols.json`
- declared `.ai/indexes/symbols/flutter/*.json` shards when using v2 manifests

Android Native:
- `.ai/indexes/symbols/android_symbols.json`
- declared `.ai/indexes/symbols/android/*.json` shards when using v2 manifests

---

# What Must Be Indexed As Symbols

## Flutter/Dart

Track:
- classes
- widgets
- controllers
- bindings
- repositories
- services
- methods/functions
- constructors
- Rx variables
- routes
- API methods
- MethodChannel calls
- callbacks
- constants
- enums

---

## Android/Kotlin

Track:
- classes
- objects
- interfaces
- Activities
- Fragments
- ViewModels
- Managers
- Services
- suspend functions
- StateFlow/SharedFlow
- lifecycle methods
- ads callbacks
- billing callbacks
- Firebase handlers
- MethodChannel handlers
- listeners
- constants

---

# Required Symbol Metadata

Every symbol must include:
- symbol name
- qualified name
- type
- platform
- language
- file path
- owner class/object
- signature
- start/end line
- callers
- callees
- state reads/writes
- side effects
- related symbols
- related files
- searchable tags

---

# Automatic Symbol Maintenance Rules

Whenever generating (creating new code), modifying, refactoring, renaming, or deleting code:

Update code and symbol records in the same scoped batch. Serialize writers to shared manifests.

Update:
- newly generated or changed symbols
- affected callers/callees
- related flows
- related feature indexes

Do NOT leave stale symbol references.
Do NOT regenerate full symbol indexes unless necessary.

---

# Cross-Language Tracing Rules

For Flutter + native Android projects:

Track:
Flutter widget/controller
→ MethodChannel.invokeMethod(...)
→ Android MethodChannel handler
→ Native manager/service
→ callback/result
→ Flutter state update

Maintain symbol links between:
- Flutter methods
- MethodChannel calls
- Kotlin handlers
- Native callbacks

---

# Android Media Permission Checklist

Apply to native Android and Flutter apps targeting Android when adding or reviewing media access, permissions, picker dependencies or release readiness.

- [ ] For user-selected photos or videos, use Android Photo Picker with a system document picker fallback. Remove unnecessary READ_MEDIA_IMAGES, READ_MEDIA_VIDEO and READ_EXTERNAL_STORAGE declarations directly from app manifests and remove runtime requests. Keep broad access only for a documented core feature that needs it. Check READ_MEDIA_AUDIO separately for audio features.
- [ ] Check support on older Android versions, including Android 9 with the Google Play services backport. For Flutter image_picker, verify the installed plugin's useAndroidPhotoPicker setting. Check the backport module declaration when applicable. Test selection, cancellation and retry without a library permission prompt. Keep camera permission separate.
- [ ] Inspect the merged manifest and merger report for affected variants, especially production release. Trace permissions added by libraries and use tools:node="remove" only where needed to suppress unnecessary inherited permissions. For publication, inspect the final APK or AAB manifest and report which artifacts were verified. A source search alone cannot confirm packaged permissions.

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

# Android Device Selection

Use the configured UI tool and identify the intended ready device before acting. Pass its serial explicitly to every targeted command. Ask if the target is ambiguous and stop on disconnect. Read the live accessibility tree before interaction and refresh it after state changes. Prefer selectors. Capture only the intended app surface and exclude sensitive content.

# Runtime UI Inspection Rules

When runtime UI inspection has been explicitly requested or is necessary because static inspection is insufficient for a visual, layout, state-rendering, navigation, tap-target, loading, empty, error, or accessibility issue:

1. Capture a fresh screenshot before changing source code.
2. Save temporary evidence under `.ai/ui-inspections/<timestamp>/`.
3. Inspect the rendered UI, then trace the affected route, state, and UI symbol through indexes.
4. Re-capture the same scenario after a fix; do not treat a successful build as visual verification.

Never capture or retain unrelated windows, secrets, personal data, or notifications.

---

# Optional Skill Activation Rules

- Do not activate `runtime-ui-inspection` automatically. Use it only when the user requests a runtime screenshot/visual validation, or when static inspection cannot diagnose a reported runtime UI issue.
- Do not activate `git-workflow-and-versioning` automatically for ordinary code changes. Use it only for commits, pushes, branches, merges, conflict resolution, release/versioning work, or when the user explicitly requests Git workflow guidance.
- Activate other skills only when their trigger clearly matches the task or the user explicitly requests them.
- For routine code changes, use the lightweight flow: inspect relevant files, modify, format, run targeted validation, and report the result.

---

# Hybrid Bug Memory & Prevention Architecture

Tri thức xử lý lỗi được quản lý theo mô hình 2 tầng (Hybrid Model):
- **Tầng 1 - Project Level (`<project>/.ai/bugs/`)**: Chứa chi tiết thực thi (hồ sơ bệnh án cụ thể): manifest (`bugindex.json`, `BUG_INDEX.md`) và shards (`.ai/bugs/<feature>/BUG-<id>.json`) gắn trực tiếp với mã nguồn, symbols, stacktrace và verification steps của từng dự án.
- **Tầng 2 - Global Level (`~/.codex/GLOBAL_BUG_PATTERNS.md`)**: Chứa các quy tắc vàng (Golden Rules) và Anti-patterns đã được khái quát hóa từ các lỗi thực tế để áp dụng phòng ngừa lỗi sớm trên tất cả các dự án.

---

# Bug Resolution Workflow

## Pre-Fix Check

Before fixing any bug:

1. Always activate `bug-memory-tracking` for bug diagnosis or fixes.
2. Activate `runtime-ui-inspection` only when runtime validation is explicitly requested or static inspection is insufficient for a rendered UI/interaction issue.

3. Read:
   - Project-level: `.ai/bugs/BUG_INDEX.md` and `.ai/bugs/bugindex.json`
   - Matching shard: `.ai/bugs/<feature>/BUG-<id>.json`
   - Global-level: `~/.codex/GLOBAL_BUG_PATTERNS.md` (để đối chiếu các Anti-pattern kinh điển)

4. Search for:
   - similar symptoms
   - related crashes
   - regressions
   - previous failed fixes
   - related affected files/functions
   - related symbols

5. Reuse:
   - known root causes
   - verified fixes
   - stable implementations
   - global prevention patterns (~/.codex/GLOBAL_BUG_PATTERNS.md)

Avoid repeating failed debugging attempts.

---

# Record & Update Rules

If the bug is new:

1. Create a new record in:
   - .ai/bugs/<feature>/BUG-<id>.json for complete details
   - .ai/bugs/BUG_INDEX.md and .ai/bugs/bugindex.json for the lightweight index entry

2. Set status:
   - OPEN
   or
   - INVESTIGATING

3. Record:
   - symptoms
   - logs/errors
   - reproduction steps
   - affected files
   - affected functions
   - affected symbols
   - suspected root cause

---

# After Fix Rules

After fixing a bug:

1. Update:
   - root cause
   - fix solution
   - fixed files
   - fixed functions
   - updated symbols
   - verification steps
   - regression notes

2. Change status:
   - FIXED
   or
   - VERIFIED

3. If applicable:
   - link related bugs
   - mark regressions
   - document risky areas

4. **Pattern Promotion (Hybrid Rule)**:
   - Nếu nguyên nhân gốc và giải pháp mang tính quy luật chung hoặc có nguy cơ tái diễn ở các dự án khác, đúc kết một quy tắc vàng (Golden Rule) hoặc Anti-pattern mới bổ sung vào ~/.codex/GLOBAL_BUG_PATTERNS.md.

---

# Query & Debugging Rules

Before answering any code-related or debugging question:
Read all relevant indexes and symbol maps first.

---

# Flutter Retrieval Sources

Read:
- .ai/indexes/CODE_INDEX_FLUTTER.md
- .ai/indexes/codeindex_flutter.json
- .ai/indexes/symbols/flutter_symbols.json
- declared Flutter architecture and symbol shards when the root files are v2 manifests

---

# Android Retrieval Sources

Read:
- `.ai/indexes/CODE_INDEX_ANDROID.md`
- `.ai/indexes/codeindex_android.json`
- `.ai/indexes/symbols/android_symbols.json`
- declared Android architecture and symbol shards when the root files are v2 manifests

---

# Bug Retrieval Sources

Read:
- `.ai/bugs/BUG_INDEX.md`
- `.ai/bugs/bugindex.json`
- matching bug shard files declared by the manifest

---

# Retrieval Priority Rules

Search in this order:
1. symbol indexes
2. feature indexes
3. bug memory
4. code indexes
5. source files

---

# Symbol Lookup Rules

Before opening full source files:
Search symbol indexes first by:
- exact symbol name
- qualified name
- class name
- tags
- callers/callees
- feature keywords

---

# Source File Access Rules

Only open full source files if:
- the index lacks required details
- implementation inspection is necessary
- architecture tracing fails
- code modifications/generations are required

Otherwise rely on semantic indexes and symbol tables first.

---

# Optimization Priorities

Always prioritize:
- function-level tracing
- semantic retrieval
- low token usage
- reuse of verified fixes
- avoiding repeated failed fixes
- architecture consistency
- incremental index & symbol maintenance
- caller/callee tracing
- symbol-level navigation
- cross-language tracing
