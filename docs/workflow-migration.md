# n8n Workflow Migration Plan

This document describes the existing `fittrack.json` workflow (68 nodes), what functionality should be preserved, what can be extracted into reusable sub-workflows, and the migration sequence for Phase 3.

## Existing Workflow Responsibilities

The current monolithic workflow (`n8n/workflows/fittrack.json`) handles:

| Responsibility | Nodes | Status |
|----------------|-------|--------|
| Meal reminders (Breakfast/Lunch/Dinner) | Cron triggers → GitHub fetch → Check category → Telegram prompt | **Preserve** — working well |
| Water reminders | Cron trigger → Telegram message | **Preserve** |
| Telegram bot commands | Manual trigger → HTTP Request (setMyCommands) | **Preserve** |
| Photo cleanup (expired/abandoned) | Cron trigger → Find expired → GitHub delete | **Preserve** |
| Telegram polling | Schedule trigger → Load offset → Get updates → Parse → Auth check | **Preserve** |
| Message interpretation | Code node (complex regex/parsing) | **Extract to sub-workflow** |
| Vision/photo analysis | Get file → Download → Prepare → Vision API → Store → Parse → Confirm | **Extract to sub-workflow** |
| Today summary | GitHub fetch → Summarize → Telegram | **Extract to tool** |
| Undo last meal | GitHub fetch → Remove last meal → Fan out → Delete photos → Update GitHub | **Extract to tool** (with safety fixes) |
| Meal logging (add/update) | GitHub fetch → Merge YAML → Update/Create GitHub → Fan out → Confirm | **Extract to tools** |
| Prayer/Meditation/Sleep logging | Interpreted in message parser → appended as activities | **Extract to sub-workflow** |

## Functionality to Preserve (Do Not Break)

1. **Meal reminders** — Cron triggers at 10:00, 13:00, 19:00 check if meal logged and prompt.
2. **Water reminders** — Cron at 11:00, 15:00, 20:00.
3. **Telegram polling** — Every 10 seconds, `getUpdates` with offset tracking.
4. **Photo handling** — Vision analysis, GitHub storage, confirmation flow, cleanup of expired/abandoned photos.
5. **Unauthorized user rejection** — Chat ID check.
6. **Bot commands** — `/menu`, `/today`, `/undo`, `/help` via `setMyCommands`.
7. **Single commit per poll** — `Merge YAML` combines all actions into one GitHub write.
8. **Retry on GitHub write** — `retryOnFail: true, maxTries: 3` on Update/Create File nodes.
9. **Photo cleanup** — Hourly cron deletes abandoned photos (30 min stale) and expired photos.

## Operations Suitable for Extraction into Reusable Sub-Workflows

| Operation | Current Location | Target Tool | Notes |
|-----------|------------------|-------------|-------|
| `get_daily_log` | N/A (new) | New sub-workflow | Read YAML, parse, return structured JSON |
| `add_meal` | Merge YAML (partial) | New sub-workflow | Read → append meal → validate → write |
| `edit_meal` | N/A (new) | New sub-workflow | Read → find by ID → merge fields → validate → write |
| `delete_meal` | N/A (new) | New sub-workflow | Read → remove by ID → validate → write |
| `undo_last_meal` | Remove Last Meal | New sub-workflow | **Must require explicit `meal_id`**, not "last in array" |
| `log_water` | Merge YAML (partial) | New sub-workflow | Read → update water → write |
| `update_metrics` | Merge YAML (partial) | New sub-workflow | Read → merge metrics → write |
| `add_workout` | Merge YAML (partial) | New sub-workflow | Read → append workout → write |
| `get_summary` | Summarize Today | New sub-workflow | **Read YAML directly from GitHub**, not `data.json` |
| `get_history` | N/A (new) | New sub-workflow | Read multiple YAML files |
| `get_calendar` | N/A (new) | New sub-workflow | Read all YAML files for month |
| `parse_message` | Interpret Message | New sub-workflow | Pure parsing, no side effects |
| `vision_analysis` | Vision Analysis + Parse Vision | New sub-workflow | Photo → LLM vision → structured meal proposal |
| `validate_daily_log` | N/A (new) | Shared Code node | Replicates `build.py` validation subset |

## How the Manager Agent Will Call These Tools

The manager agent (LangChain node) will have each sub-workflow registered as a `@n8n/n8n-nodes-langchain.toolWorkflow`. Tool invocation flow:

1. Agent receives user message.
2. Agent classifies intent and extracts parameters.
3. Agent calls appropriate tool via `Execute Workflow` node.
4. Tool sub-workflow:
   - Reads current `logs/{date}.yaml` from GitHub.
   - Validates input parameters.
   - Performs mutation on parsed object.
   - Runs validation (shared Code node).
   - Writes updated YAML to GitHub (single commit).
   - Returns structured result to agent.
5. Agent formats response to user.

**Tool boundaries:** Tools are stateless. No LLM calls inside tools. All decisions (clarification, confirmation) happen in the agent.

## Existing Nodes That Can Be Reused

| Node | Reuse As |
|------|----------|
| `Load Offset` / `Get Telegram Updates` / `Parse Updates & Advance Offset` | Keep in main polling workflow |
| `Authorized User?` / `Send Unauthorized Reply` | Keep in main polling workflow |
| `Cron Breakfast/Lunch/Dinner` + fetch/check/prompt | Keep as reminder workflow |
| `Water Reminder` | Keep as reminder workflow |
| `Cleanup Expired Photos` + `Find Expired Photos` + `Delete Expired Photo` | Keep as cleanup workflow |
| `Get Telegram File` / `Download Photo` / `Prepare Image` / `Store Image` | Reuse in `vision_analysis` sub-workflow |
| `Merge YAML` logic | **Refactor** into individual tool sub-workflows (each tool does its own merge) |
| `Update GitHub File` / `Create GitHub File` pattern | Reuse in each mutating tool |
| `Fan Out Logged` / `Log Confirmation` / `Log Failed` | Pattern reused in each mutating tool |

## Operations Needing Refactoring

| Operation | Current Issue | Fix |
|-----------|---------------|-----|
| `undo_last_meal` | Removes "last meal in YAML array" — unsafe, not idempotent | Require explicit `meal_id`; re-read GitHub before write; check SHA for concurrency |
| `Merge YAML` | Single node handles all mutations (add meal, update metrics, add workout, log prayer/meditation/sleep) | Split: each tool does its own read-modify-write |
| `Interpret Message` | Monolithic parser with prayer/meditation/sleep logic mixed in | Extract pure parsing logic; keep command routing in agent |
| `Summarize Today` | Reads YAML but parses with regex (fragile) | Reimplement using proper YAML parse + `build.py` logic |
| `Remove Last Meal` | String manipulation on YAML lines | Use proper YAML parse → remove by ID → serialize |
| Confirmation handling | Ad-hoc in workflow (e.g., `Confirm Vision`) | Standardize: deterministic pending-operation lifecycle with SHA check |

## Phase Status

| Phase | Status | Artifacts |
|-------|--------|-----------|
| 3A — Shared GitHub/YAML infrastructure | **Implemented, not deployed** | [GitHub Read](workflow-github-read.md), [YAML Parse/Validate/Serialize](workflow-yaml-parse-serialize.md), [GitHub Write](workflow-github-write.md), [test report](phase-3a-test-report.md) |
| 3B — Read-only tool workflows | **Implemented, not deployed** | [get_daily_log](workflow-get-daily-log.md), [get_summary](workflow-get-summary.md), [get_history](workflow-get-history.md), [get_calendar](workflow-get-calendar.md), [Phase 3B test report](phase-3b-test-report.md) |
| 3C — Mutating tool workflows | Planned | `add_meal`, `log_water`, `update_metrics`, `add_workout`, `edit_meal`, `delete_meal`, `undo_last_meal` |
| 3D — Confirmation & idempotency | Planned | Pending operations, idempotency claims |
| 3E — Message parsing & vision | Planned | `parse_message`, `vision_analysis` |
| 3F — Deprecate inline logic | Planned | Main workflow becomes poll → route → reply |

## Migration Sequence (Minimal Disruption)

### Phase 3A: Shared Infrastructure (Implemented)
1. `FT - GitHub Read` — read a file with its SHA, or list a directory, with explicit missing/auth/permission/network classification.
2. `FT - YAML` — parse the supported YAML subset, validate daily logs against the `build.py` subset, serialize preserving unknown fields.
3. `FT - GitHub Write` — create or update with the SHA from the read; structured conflict, no blind retry.
4. Test the three workflows in isolation. Live GitHub and the production n8n instance are not wired yet.

See the [Phase 3A test report](phase-3a-test-report.md) for what was and was not executed.

### Phase 3B: Read-Only Tool Workflows (Implemented)
5. `get_daily_log` — `FT - GitHub Read` (file) → `FT - YAML` (parse, `schema: daily_log`) → camelCase builder entry inside `data`.
6. `get_summary` — `get_daily_log` → `profile.yaml` via `FT - GitHub Read`/`FT - YAML` → deterministic summary (net = calories − workoutCalories, profile target fallback).
7. `get_history` — `FT - GitHub Read` (list) → select dates → SplitInBatches loop calling `get_daily_log` per date → compact per-date summaries + warnings.
8. `get_calendar` — list → select year/month dates → SplitInBatches loop → compact per-date summaries; leap-year aware.
9. All four import into n8n 2.45.7 and pass the Code-node harness; they are **not yet registered as agent tools** and live GitHub execution has not been run. See the [Phase 3B test report](phase-3b-test-report.md).

### Phase 3C: Mutating Tool Workflows (One at a Time)
10. Create `add_meal` sub-workflow (read → append → validate → write).
    - Call `FT - GitHub Read`, `FT - YAML`, `FT - GitHub Write`; do not copy their Code nodes.
    - Add mandatory `idempotency_key` parameter (`chat_id:message_id`).
11. Create `log_water` sub-workflow.
12. Create `update_metrics` sub-workflow.
13. Create `add_workout` sub-workflow.
14. Create `edit_meal` sub-workflow (requires confirmation lifecycle).
15. Create `delete_meal` sub-workflow (requires confirmation lifecycle).
16. Create `undo_last_meal` sub-workflow (requires `meal_id`, confirmation lifecycle).

### Phase 3D: Confirmation & Idempotency Infrastructure
17. Implement `pending_operations` SQLite workflow (store/retrieve/expire).
18. Implement `idempotency` SQLite workflow (claim key, replay result, conflict detection).
19. Wire confirmation lifecycle into `edit_meal`, `delete_meal`, `undo_last_meal`.

### Phase 3E: Message Parsing & Vision
20. Extract `parse_message` sub-workflow (pure function).
21. Extract `vision_analysis` sub-workflow (photo → structured meal).
22. Update main polling workflow to call tools instead of inline logic.

### Phase 3F: Deprecate Inline Logic
23. Remove `Merge YAML`, `Remove Last Meal`, `Summarize Today` from main workflow.
24. Keep main workflow as: Poll → Parse → Route to tools → Reply.
25. Keep reminders, cleanup, bot commands in separate workflows.

## Manual n8n Configuration (Phase 3A)

The exported workflows contain no instance-specific IDs except the credential reference. To install them:

1. **Import** each file from `n8n/workflows/` (`fittrack_github_read.json`, `fittrack_yaml.json`, `fittrack_github_write.json`) via Workflows → Import from File, or `n8n import:workflow --separate --input=<dir>`. Leave them **inactive**: they are sub-workflows, not schedules or webhooks.
2. **Assign the GitHub credential.** The exports reference credential ID `github-cred-id`. On a different instance, open each HTTP Request node (`Get File`, `List Directory`, `Update File`, `Create File`) and select the instance's GitHub API credential. Do not paste a token into a node or into the JSON. The credential needs Contents read, and Contents read/write for the write workflow. See [Agent architecture](agent-architecture.md).
3. **Record the workflow IDs.** n8n assigns new IDs on import. Future tool workflows call these by ID from an Execute Workflow node with **Wait for Sub-Workflow** enabled. Keep the mapping (for example in `docs/agent-architecture.md`) rather than hard-coding IDs in docs.
4. **Verify one read.** Execute `FT - GitHub Read` manually with `{"date": "<an existing log date>"}` and confirm `success: true` plus a 40-hex `sha`. A missing credential surfaces as `GITHUB_AUTH_ERROR` or `GITHUB_PERMISSION_ERROR`, not as `FILE_NOT_FOUND`.
5. **Do not activate or schedule** these workflows; `FT - GitHub Write` must only run from a tool after a read.

No environment variables, SQLite tables or n8n settings are required for Phase 3A.

## Manual n8n Configuration (Phase 3B)

The four read-only tool exports reference the Phase 3A workflows and the shared credential by placeholder ID. To install them after Phase 3A:

1. **Import** `fittrack_get_daily_log.json`, `fittrack_get_summary.json`, `fittrack_get_history.json`, `fittrack_get_calendar.json` from `n8n/workflows/`. Leave them **inactive** (sub-workflows, not schedules or webhooks).
2. **Wire the Execute Workflow IDs.** Each tool's Execute Workflow nodes carry placeholder `workflowId` values. After import, set them to the real IDs:
   - `FT - get daily_log`: **Read YAML from GitHub** → Phase 3A `FT - GitHub Read`; **Parse YAML** → `FT - YAML`.
   - `FT - get summary`: **Call get_daily_log** → `FT - get daily_log`; **Read Profile** → `FT - GitHub Read`; **Parse Profile** → `FT - YAML`.
   - `FT - get history`: **List Logs** → `FT - GitHub Read`; **Call get_daily_log** → `FT - get daily_log`.
   - `FT - get calendar`: **List Logs** → `FT - GitHub Read`; **Call get_daily_log** → `FT - get daily_log`.
3. **Credential.** No new credential is needed; the tools reuse the instance GitHub API credential configured in Phase 3A.
4. **Verify one read.** Execute `FT - get daily_log` with `{"date": "<an existing log date>"}` and confirm `success: true` with a builder-shaped `data` entry.

No environment variables, SQLite tables or n8n settings are required for Phase 3B.

## Note: GitHub Read `per_page=100`

`FT - GitHub Read` now appends `per_page=100` to the Contents API URL for both file and list requests. This is an interface change from Phase 3A: the `api_url` field in the read context includes `per_page=100`. The Phase 3A harness assertions were updated to match. Directory listings are capped at 100 entries and are not paginated further; `get_history`/`get_calendar` therefore see at most the most-recent 100 log files.

## Preserving Working Behavior

Throughout migration, ensure:

- **Photo processing** continues to work: vision analysis → GitHub storage → confirmation → meal logging.
- **Telegram polling** continues at 10s interval with offset tracking.
- **Reminders** fire at correct times with correct prompts.
- **Cleanup** deletes abandoned photos (30 min stale) and expired photos.
- **Single commit per poll** maintained (each tool does one commit; agent sequences tools).
- **Retry behaviour** — the existing workflow keeps its original `retryOnFail` settings until each path is migrated. Phase 3A+ SHA-protected writes disable n8n-level retries: after a conflict or ambiguous network error the caller re-reads and reconciles instead of resending the same write.
- **Unauthorized user rejection** preserved.

## Risk Mitigation

| Risk | Mitigation |
|------|------------|
| Breaking existing meal logging | Test `add_meal` tool against historical logs before deprecating `Merge YAML` |
| Losing photo cleanup | Keep cleanup workflow separate; do not modify |
| Concurrent modification loss | Implement SHA check in all mutating tools from day one |
| Agent calling wrong tool | Comprehensive system prompt with tool descriptions and examples |
| Validation divergence | Shared `Validate Daily Log` Code node used by all tools + `build.py` |

## Rollback Plan

If a tool sub-workflow causes issues:
1. Disable the tool in the agent (remove from tool list).
2. Re-enable the corresponding inline logic in the main workflow temporarily.
3. Fix and re-test the sub-workflow.
4. Re-enable the tool.

The main workflow is not deleted until all tools are verified in production.

## Open Questions for Phase 3

1. **SQLite for pending operations**: Use n8n's built-in SQLite or external? (n8n has SQLite node; can use workflow static data for simple cases, but SQLite is more durable).
2. **Tool versioning**: How to update tools without breaking agent? (Tool name includes version? Or always backward compatible?)
3. **Shared validation Code node**: How to share across sub-workflows? (n8n doesn't have shared Code nodes; duplicate or use Execute Workflow for validation).
4. **Agent memory**: Windowed memory vs. full conversation? (n8n LangChain agent supports `windowBufferMemory` with SQLite).
5. **Timezone**: Ensure `$now` in n8n matches user timezone for meal reminders and log dates.