# FT - get calendar

`n8n/workflows/fittrack_get_calendar.json` — lists the `logs` directory, selects the dates for a year (and optional month), reads each through `get_daily_log`, and returns a calendar-oriented view.

**Purpose:** Calendar view of logged days for the agent.

## Input Contract

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `year` | integer | No | current year | |
| `month` | integer 1..12 | No | omitted → whole-year view | |

Invalid `year`/`month` returns `INVALID_INPUT`.

## Output Contract (success)

```json
{
  "success": true,
  "year": 2024,
  "month": 2,
  "available_dates": ["2024-02-01", "2024-02-29"],
  "count": 2,
  "days": [
    { "date": "2024-02-29", "weight": 74.0, "calories": 1760, "protein": 127, "steps": 8423, "meal_count": 4, "workout_count": 1 }
  ],
  "warnings": [],
  "skipped_count": 0
}
```

## Output Contract (failure)

```json
{ "success": false, "error": "INVALID_INPUT", "message": "month must be 1..12." }
```

## Behaviour

1. Validate `year`/`month`; default `year` to the current year.
2. List `logs` via `FT - GitHub Read` (`mode: list`); a list failure returns a `GITHUB_*` error envelope.
3. Select `YYYY-MM-DD` dates matching the year (and month prefix when given), sorted ascending.
4. Read each date through `get_daily_log` (SplitInBatches, one file per iteration).
5. Aggregate into `days`; unreadable/unparseable dates are reported in `warnings` / `skipped_count`.

## Notes & Limitations

- **Leap years / boundaries** are handled by calendar-valid date selection (e.g. `2024-02-29` is included, `2023-02-29` never appears). Missing dates are simply absent — never fabricated or zero-filled.
- **Pagination:** directory listing requests `per_page=100`; see `workflow-github-read.md`.

## Error Codes

`INVALID_INPUT`, `FILE_NOT_FOUND`, `GITHUB_AUTH_ERROR`, `GITHUB_PERMISSION_ERROR`, `GITHUB_NETWORK_ERROR`, `YAML_PARSE_ERROR`, `VALIDATION_ERROR`, `PARTIAL_DATA`.

## Dependencies

- `FT - get daily_log` (Phase 3B), `FT - GitHub Read` (Phase 3A)
- No GitHub writes, no SQLite, no LLM calls.

## Manual n8n Import Configuration

1. Import `n8n/workflows/fittrack_get_calendar.json` (leave **inactive**).
2. Set **List Logs** `workflowId` to the Phase 3A `FT - GitHub Read` ID.
3. Set **Call get_daily_log** `workflowId` to the imported `FT - get daily_log` ID.
4. Reuses the instance `githubApi` credential.