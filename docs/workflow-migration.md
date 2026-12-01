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

## Migration Sequence (Minimal Disruption)

### Phase 3a: Extract Read-Only Tools (No Write Risk)
1. Create `get_daily_log` sub-workflow.
2. Create `get_summary` sub-workflow (reads YAML directly from GitHub).
3. Create `get_history` sub-workflow.
4. Create `get_calendar` sub-workflow.
4. Register all as tools; test with agent.

### Phase 3b: Extract Mutating Tools (One at a Time)
5. Create `add_meal` sub-workflow (read → append → validate → write).
   - Reuse `Update GitHub File` / `Create GitHub File` pattern.
   - Add `idempotency_key` parameter (optional, for Phase 3).
6. Create `log_water` sub-workflow.
7. Create `update_metrics` sub-workflow.
8. Create `add_workout` sub-workflow.
9. Create `edit_meal` sub-workflow (requires confirmation lifecycle).
10. Create `delete_meal` sub-workflow (requires confirmation lifecycle).
11. Create `undo_last_meal` sub-workflow (requires `meal_id`, confirmation lifecycle).

### Phase 3c: Confirmation & Idempotency Infrastructure
12. Implement `pending_operations` SQLite workflow (store/retrieve/expire).
13. Implement `idempotency_keys` SQLite workflow.
14. Wire confirmation lifecycle into `edit_meal`, `delete_meal`, `undo_last_meal`.
15. Add SHA-based concurrent modification detection.

### Phase 3d: Message Parsing & Vision
16. Extract `parse_message` sub-workflow (pure function).
17. Extract `vision_analysis` sub-workflow (photo → structured meal).
18. Update main polling workflow to call tools instead of inline logic.

### Phase 3e: Deprecate Inline Logic
19. Remove `Merge YAML`, `Remove Last Meal`, `Summarize Today` from main workflow.
20. Keep main workflow as: Poll → Parse → Route to tools → Reply.
21. Keep reminders, cleanup, bot commands in separate workflows.

## Preserving Working Behavior

Throughout migration, ensure:

- **Photo processing** continues to work: vision analysis → GitHub storage → confirmation → meal logging.
- **Telegram polling** continues at 10s interval with offset tracking.
- **Reminders** fire at correct times with correct prompts.
- **Cleanup** deletes abandoned photos (30 min stale) and expired photos.
- **Single commit per poll** maintained (each tool does one commit; agent sequences tools).
- **Retry on GitHub write** (`retryOnFail: true, maxTries: 3`) on all mutating tools.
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