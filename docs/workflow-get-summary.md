# FT - get summary

`n8n/workflows/fittrack_get_summary.json` — returns a concise calculated summary for one day, reusing `get_daily_log` for the source data and `profile.yaml` for target fallback.

**Purpose:** Deterministic per-day summary (consumed vs. target) for the agent.

## Input Contract

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `date` | string `YYYY-MM-DD` | No | today (workflow TZ) | Calendar-valid date. |

## Output Contract (success)

```json
{
  "success": true,
  "date": "2026-11-27",
  "weight": 74.0,
  "calories": 1760, "calories_target": 2620,
  "protein": 127, "protein_target": 133,
  "carbs": 0, "fat": 0,
  "water": 0.0, "water_target": 2.6,
  "steps": 8423, "steps_goal": 10000,
  "workout_calories": 350,
  "meal_count": 4,
  "workout_count": 1,
  "net_calories": 1410,
  "remaining_calories": 860,
  "remaining_protein": 6,
  "status": "complete"
}
```

## Output Contract (failure)

```json
{ "success": false, "error": "FILE_NOT_FOUND", "message": "No log exists for 2026-12-02", "date": "2026-12-02" }
```

## Field Semantics

- **net_calories** = `calories − workout_calories` (builder semantics, `build.py`).
- **weight** is `null` when not recorded (the `0` sentinel), never a fabricated `0`.
- **status** is `complete` when the day has meals or calories logged, otherwise `partial`.
- **remaining_calories / remaining_protein** are `null` unless the corresponding target is `> 0`.
- **Targets** use the explicit-zero fallback: a positive value in the log wins; a `0`/omitted target is filled from `profile.yaml` (TDEE, protein, water). Unavailable values are never presented as a recorded zero except where the log records a real `0`.

## Calculation / Target Resolution

1. Call `get_daily_log` for the date; on failure, propagate its error envelope.
2. Read `profile.yaml` through `FT - GitHub Read` + `FT - YAML` (`schema: none`).
3. Compute profile targets (`tdee`, `protein_target`, `water_target`) with the builder formula, using the day's weight (or `70` when unrecorded).
4. Resolve each target: `entry.<target> || profileTarget || 0`.

## Error Codes

`INVALID_INPUT`, `FILE_NOT_FOUND`, `GITHUB_AUTH_ERROR`, `GITHUB_PERMISSION_ERROR`, `GITHUB_NETWORK_ERROR`, `YAML_PARSE_ERROR`, `VALIDATION_ERROR`.

## Dependencies

- `FT - get daily_log` (Phase 3B)
- `FT - GitHub Read`, `FT - YAML` (Phase 3A)
- No SQLite, no LLM calls, no GitHub writes.

## Manual n8n Import Configuration

1. Import `n8n/workflows/fittrack_get_summary.json` (leave **inactive**).
2. Set the **Call get_daily_log** Execute Workflow node's `workflowId` to the imported `FT - get daily_log` ID.
3. Set **Read Profile** / **Parse Profile** `workflowId` to the Phase 3A `FT - GitHub Read` / `FT - YAML` IDs.
4. Reuses the instance `githubApi` credential; no extra configuration.