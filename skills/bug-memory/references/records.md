# Ví dụ định dạng hồ sơ

Ưu tiên schema hiện có của dự án. Ví dụ dưới đây dành cho kho V2 mới. Chỉ dùng mã mẫu có thực trong kho dùng chung. Ghi ngày vào ghi chú khi có thay đổi.

## Root Manifest Format

Keep `.ai/bugs/bugindex.json` valid JSON:

```json
{
  "schema": "bug-index-manifest-v2",
  "bugs": [
    {
      "id": "BUG-0001",
      "title": "Required access bottom sheet cannot be restored",
      "status": "VERIFIED",
      "feature": "permission",
      "severity": "high",
      "affected_symbols": [
        "RequiredAccessBottomSheet",
        "RequiredAccessBottomSheet.onResume"
      ],
      "shard": ".ai/bugs/permission/BUG-0001.json",
      "global_pattern": "PAT-LIFECYCLE-001"
    }
  ]
}
```

## Bug Shard Format

```json
{
  "id": "BUG-0001",
  "title": "Required access bottom sheet cannot be restored",
  "status": "VERIFIED",
  "feature": "permission",
  "severity": "high",
  "global_pattern": "PAT-LIFECYCLE-001",
  "affected_files": [
    "app/src/main/java/.../RequiredAccessBottomSheet.kt"
  ],
  "affected_symbols": [
    "RequiredAccessBottomSheet",
    "RequiredAccessBottomSheet.onResume"
  ],
  "symptoms": [
    "App crashes during startup with Fragment$InstantiationException: could not find Fragment constructor."
  ],
  "logs": [
    "Unable to instantiate fragment RequiredAccessBottomSheet"
  ],
  "reproduction_steps": [
    "Show RequiredAccessBottomSheet",
    "Recreate the activity or restore process",
    "Launch app"
  ],
  "root_cause": "RequiredAccessBottomSheet declared a required constructor parameter. FragmentManager restores fragments using a no-argument constructor.",
  "fix": "Removed constructor parameters and used FragmentResult with stable key.",
  "fixed_files": [
    "app/src/main/java/.../RequiredAccessBottomSheet.kt"
  ],
  "verification_steps": [
    ":app:compileDebugKotlin",
    "Process death and recreation test"
  ],
  "verification_result": "passed",
  "regression_risk": "Low. Relies on standard AndroidX FragmentResult APIs.",
  "related_bugs": [],
  "notes": []
}
```

## `.ai/bugs/BUG_INDEX.md` Format

Keep one short line per bug, grouped by status or feature:

```markdown
| ID | Status | Feature | Global Pattern | Title | Record |
| --- | --- | --- | --- | --- | --- |
| BUG-0001 | VERIFIED | permission | PAT-LIFECYCLE-001 | Required access bottom sheet cannot be restored | .ai/bugs/permission/BUG-0001.json |
```
