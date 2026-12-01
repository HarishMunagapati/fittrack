# FT - get daily_log

`n8n/workflows/fittrack_get_daily_log.json` — reads a daily log by date from GitHub, parses it with the YAML subset parser, and returns the structured data.

**Purpose:** Retrieve the complete structured daily log for a requested date.

## Input Contract

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `date` | string `YYYY-MM-DD` | No | today (workflow TZ) | Calendar-valid date. If omitted, uses `$now.format('YYYY-MM-DD'). |

## Output Contract (success)

```json
{
  "success": true,
  "date": "2026-12-01",
  "content": { "date": "2026-12-01", "weight": 74, "meals": [...] }
}
```

## Output Contract (failure)

```json
{
  "success": false,
  "error": "FILE_NOT_FOUND",
  "message": "No log exists for 2026-12-02",
  "date": "2026-12-02"
}
```

## Error Codes

| `error_code` | Cause |
|--------------|-------|
| `INVALID_INPUT` | `date` provided but not `YYYY-MM-DD` format |
| `FILE_NOT_FOUND` | No log file for the requested date |
| `GITHUB_AUTH_ERROR` | 401 from GitHub |
| `GITHUB_PERMISSION_ERROR` | 403 from GitHub |
| `GITHUB_NETWORK_ERROR` | 403 rate limit, 429, 5xx, transport error |

## Implementation Details

1. Validate the `date` field (defaults to today in workflow timezone).
2. Call `FT - GitHub Read` with `path: logs/{date}.yaml`.
3. If `exists: false` → return `FILE_NOT_FOUND` envelope.
4. If read error → return error envelope with `error_code`/`error_message`.
5. Call `FT - YAML` with `operation: parse`, `schema: daily_log`, and the read `sha`/`source_path`.
6. If parse/validation fails → return `VALIDATION_ERROR` envelope.
7. Return `{success: true, date, content: parsed.data}` envelope.

## Calling Expectations

- Call through Execute Workflow with **Wait for Sub-Workflow** enabled.
- The tool has no secret/credential requirements; it reuses the `githubApi` credential from the caller's workflow context.
- The `date` default of "today" uses the n8n workflow timezone configured for the instance.

## Dependencies

- `FT - GitHub Read` (Phase 3A)
- `FT - YAML` (Phase 3A)
- No SQLite, no external databases, no LLM calls.

## Manual n8n Import Configuration

1. Import `n8n/workflows/fittrack_get_daily_log.json` into n8n (leave **inactive**).
2. On the **Execute Workflow** node that calls this tool, select the workflow ID of the imported `fittrack_get_daily_log` from the **Workflow ID** dropdown (or set via the `workflowId` parameter).
3. The tool reuses the instance's existing GitHub API credential (set on the `FT - GitHub Read` node in the Phase 3A workflow). No additional configuration needed.
