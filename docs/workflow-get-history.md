# FT - get history

`n8n/workflows/fittrack_get_history.json` — lists the `logs` directory, filters by date range, reads up to `limit` days through `get_daily_log`, and returns compact per-date summaries.

**Purpose:** Historical summaries for a requested period.

## Input Contract

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `start_date` | string `YYYY-MM-DD` | No | 30 days before today | Inclusive. |
| `end_date` | string `YYYY-MM-DD` | No | today | Inclusive. |
| `limit` | integer 1..365 | No | 30 | Most-recent N days within the range. |

Validation: `start_date <= end_date`; `limit` within 1..365. Invalid input returns `INVALID_INPUT`.

## Output Contract (success)

```json
{
  "success": true,
  "start_date": "2026-11-01",
  "end_date": "2026-11-30",
  "limit": 30,
  "total_matched": 12,
  "days": [
    {
      "date": "2026-11-27",
      "weight": 74.0,
      "calories": 1760, "calories_target": 0,
      "protein": 127, "protein_target": 0,
      "water": 0.0,
      "steps": 8423, "steps_goal": 10000,
      "workout_calories": 350,
      "meal_count": 4,
      "workout_count": 1,
      "net_calories": 1410
    }
  ],
  "warnings": ["2026-11-28: YAML_PARSE_ERROR: line 5: ..."],
  "skipped_count": 1
}
```

## Output Contract (failure)

```json
{ "success": false, "error": "INVALID_INPUT", "message": "limit must be 1..365." }
```

## Behaviour

1. Validate inputs; default the range.
2. List `logs` via `FT - GitHub Read` (`mode: list`). A list failure returns a `GITHUB_*` error envelope.
3. Keep valid `YYYY-MM-DD.yaml` filenames within the range, sort chronologically, take the most-recent `limit`.
4. For each selected date, call `get_daily_log` (one file per iteration via SplitInBatches) — only `limit` files are read.
5. Aggregate entries; files that fail to read/parse are reported in `warnings` / `skipped_count`, never as valid records.

## Notes & Limitations

- **Targets** come from each log as stored; the profile-derived fallback is applied by `get_summary`, not here (a day with no stored target shows `0`).
- **Pagination:** directory listing requests `per_page=100`. Repositories with more than one page of logs are not fully followed; see `workflow-github-read.md`.

## Error Codes

`INVALID_INPUT`, `FILE_NOT_FOUND`, `GITHUB_AUTH_ERROR`, `GITHUB_PERMISSION_ERROR`, `GITHUB_NETWORK_ERROR`, `YAML_PARSE_ERROR`, `VALIDATION_ERROR`, `PARTIAL_DATA`.

## Dependencies

- `FT - get daily_log` (Phase 3B), `FT - GitHub Read` (Phase 3A)
- No GitHub writes, no SQLite, no LLM calls.

## Manual n8n Import Configuration

1. Import `n8n/workflows/fittrack_get_history.json` (leave **inactive**).
2. Set **List Logs** `workflowId` to the Phase 3A `FT - GitHub Read` ID.
3. Set **Call get_daily_log** `workflowId` to the imported `FT - get daily_log` ID.
4. Reuses the instance `githubApi` credential.