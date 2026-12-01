# FitTrack AI Agent Architecture

## Overview

```
Telegram → n8n Manager AI Agent → reusable n8n workflow tools → GitHub YAML → build.py → data.json/profile.json → website
```

This document describes the single-manager-agent architecture, tool boundaries, and data flow. Multi-agent swarms are explicitly out of scope.

## Components

### 1. Telegram (user interface)
- User sends messages (text, photos).
- n8n Telegram trigger receives updates via long-polling (`getUpdates`).
- No public webhook required; works behind firewall.

### 2. n8n Manager AI Agent (orchestrator)
- **Single LangChain agent** with access to all FitTrack tools.
- System prompt defines role, available tools, and behavioural guardrails.
- Maintains conversation context via n8n memory (windowed, SQLite-backed for durability).
- Decides which tool to call based on user intent.
- Handles clarification, confirmation, and error messaging.

### 3. Reusable n8n Workflow Tools (deterministic operations)
Each tool is an **Execute Workflow** node (sub-workflow) exposed to the agent via `@n8n/n8n-nodes-langchain.toolWorkflow`. Tools:
- Encapsulate GitHub read/modify/write logic.
- Validate inputs **before** any write.
- Perform calculations (nutrition totals, net calories, etc.) in Code nodes.
- Return structured JSON results to the agent.
- Are stateless and idempotent where possible.

Tools list: `get_daily_log`, `add_meal`, `edit_meal`, `delete_meal`, `undo_last_meal`, `log_water`, `update_metrics`, `add_workout`, `get_summary`, `get_history`, `get_calendar`.

### 4. GitHub (storage)
- Daily logs: `logs/YYYY-MM-DD.yaml` (source of truth).
- Photos: `media/YYYY-MM-DD/` (optional).
- n8n uses GitHub API nodes (authenticated with PAT) for read/append/commit.
- **All writes go through the tool sub-workflows**, never directly from the agent.

### 5. build.py (build step)
- Runs on every push to `logs/` or `profile.yaml` (GitHub Actions).
- Validates all YAML files.
- Generates `data.json` and `profile.json`.
- Commits generated files with `[skip ci]`.

### 6. Website (read-only consumer)
- Static `index.html` + `scripts.js` reads `data.json`/`profile.json`.
- No write path.

### 7. FreeLLMAPI (LLM endpoint)
- Called by the n8n LangChain agent node.
- Model, URL, and parameters configured in n8n workflow (Config Set node or credentials).

## Manager Agent Responsibilities

| Responsibility | Detail |
|----------------|--------|
| Intent classification | Map user message → tool + parameters. |
| Parameter extraction | Parse structured args from natural language (time, food names, numbers). |
| Clarification | Ask follow-up when required params are missing/ambiguous. |
| Confirmation | Request explicit confirmation for destructive actions (delete, undo, edit). **Enforced via deterministic pending-operation lifecycle, not LLM honour system.** |
| Tool sequencing | Call tools in correct order (e.g., read log → modify → write). |
| Error handling | Surface tool errors to user in plain language; suggest recovery. |
| Context management | Track current day, pending confirmations, recent meals. |
| Response formatting | Compose user-facing reply from tool results. |

## Tool Responsibilities

| Responsibility | Detail |
|----------------|--------|
| Input validation | Reject invalid/missing params before GitHub access. |
| GitHub read | Fetch current `logs/YYYY-MM-DD.yaml` (and `profile.yaml` if needed). |
| Deterministic mutation | Apply the requested change to the parsed YAML object. |
| Calculation | Recompute meal totals, day totals, net calories. |
| GitHub write | Commit updated YAML (single commit per tool invocation). |
| Output | Return structured result (success, new state, IDs, warnings). |

**Tools do not**: call the LLM, make decisions about user intent, or generate free-form text.

## FreeLLMAPI Integration

- Configured once in the n8n workflow (Config Set node or environment).
- Agent node uses `FreeLLMAPI` as the model provider.
- Temperature low (0–0.2) for deterministic tool calling.
- System prompt includes: tool descriptions, date handling rules, confirmation requirements, and example interactions.

## n8n Workflow Boundaries

| Workflow | Purpose | Trigger |
|----------|---------|---------|
| Main agent | Telegram polling → agent → tools → reply | Telegram Trigger (polling) |
| `get_daily_log` | Read and return parsed day | Execute Workflow (tool) |
| `add_meal` | Append meal to day | Execute Workflow (tool) |
| `edit_meal` | Modify existing meal by ID | Execute Workflow (tool) |
| `delete_meal` | Remove meal by ID | Execute Workflow (tool) |
| `undo_last_meal` | Remove specific meal by ID | Execute Workflow (tool) |
| `log_water` | Increment water field | Execute Workflow (tool) |
| `update_metrics` | Update weight/steps/sleep/body metrics | Execute Workflow (tool) |
| `add_workout` | Append workout | Execute Workflow (tool) |
| `get_summary` | Compute period summary from YAML | Execute Workflow (tool) |
| `get_history` | Query historical entries | Execute Workflow (tool) |
| `get_calendar` | Return month view with logged days | Execute Workflow (tool) |
| Photo cleanup (existing) | Delete abandoned/expired photos | Cron (hourly) |

## GitHub Read/Write Operations

- **Read**: `Get File` node → parse YAML in Code node.
- **Modify**: Code node mutates the parsed object (adds/edits/deletes meal, updates fields).
- **Validate**: Code node runs same validation logic as `build.py` (portable subset).
- **Write**: `Create File` or `Update File` node with commit message.
- **Concurrency**: Single production execution limit (`N8N_CONCURRENCY_PRODUCTION_LIMIT=1`) prevents overlapping polls from overwriting each other. Each tool invocation is a single commit.

## Deterministic Validation

- Tools replicate the subset of `build.py` validation relevant to their mutation (meal ID uniqueness, array lengths, non-negative integers, boolean/fraction rejection for integer fields).
- Shared validation Code node (`Validate Daily Log`) called by mutating tools before write.
- If validation fails, tool returns error; agent surfaces to user — **no partial write**.

## Confirmation Handling (Deterministic Lifecycle)

The LLM is **not** the enforcement mechanism for destructive-operation confirmation. Instead, a deterministic confirmation lifecycle is implemented at the tool/workflow level:

| Step | Description |
|------|-------------|
| 1. Read | Tool reads current daily log from GitHub. |
| 2. Prepare | Tool prepares proposed change (diff). |
| 3. Generate ID | Tool generates unique pending operation ID (`op_YYYYMMDD_HHMMSS_XXX`). |
| 4. Store | Operation stored with: `chat_id`, `date`, `type`, `target_id`, `expiry`, `github_sha`, `payload`. |
| 5. Present | Agent presents proposed change to user with the operation ID. |
| 6. Confirm | User confirms by referencing the operation ID (e.g., "yes op_20261127_123456_abc"). |
| 7. Recheck | Tool re-reads GitHub file; verifies SHA matches stored `github_sha`. |
| 8. Apply/Reject | If SHA matches, apply operation. If SHA changed, reject and request renewed confirmation. |
| 9. Complete | Mark pending operation completed or expired. |

### Confirmation Requirements

| Tool | Confirmation Required | Reason |
|------|----------------------|--------|
| `add_meal` | No | Echoes parsed meal for implicit confirmation. |
| `edit_meal` | **Yes** | Destructive modification; shows diff. |
| `delete_meal` | **Yes** | Deletion; shows meal details. |
| `undo_last_meal` | **Yes** | Deletion; shows meal details. |
| `log_water` | No | Non-destructive increment. |
| `update_metrics` | No | Echoes new values; non-destructive. |
| `add_workout` | No | Echoes parsed workout; non-destructive. |
| `get_*` | No | Read-only. |

Agent tracks pending confirmations in memory (SQLite-backed for durability). A follow-up "yes <operation_id>"/"no <operation_id>" resolves the pending action.

**State storage (Phase 3):** SQLite table `pending_operations (id TEXT PRIMARY KEY, chat_id TEXT, date TEXT, type TEXT, target_id TEXT, payload JSON, github_sha TEXT, expires_at TIMESTAMP, status TEXT)`.

## Error Handling

| Error source | Agent response |
|--------------|----------------|
| Tool validation error | "I couldn't log that: {specific reason}. Please check …" |
| GitHub API error (404, 409, 5xx) | "Sync issue with GitHub. Retrying…" → tool retries via `retryOnFail`. |
| LLM tool-call malformed | "I misunderstood. Could you rephrase?" |
| Build validation failure (post-commit) | Next `build.py` run catches it; agent not involved. |
| Confirmation expired | "Confirmation expired. Please re-request the action." |
| Concurrent modification (SHA mismatch) | "The log was modified since you confirmed. Please review and confirm again." |

## Concurrency & Duplicate Requests

- **Telegram polling**: Single execution limit ensures sequential processing.
- **Idempotency keys**: Not yet implemented in n8n. Designed for Phase 3:
  - Mutating tools accept optional `idempotency_key` (e.g., Telegram `message_id`).
  - SQLite table `idempotency_keys (key TEXT PRIMARY KEY, meal_id TEXT, created_at TIMESTAMP)` stores completed operations.
  - On repeated call with same key, tool returns previous result instead of re-executing.
- **Current mitigation**: `update_id` offset deduplicates within same poll. Single execution limit prevents overlapping polls from overwriting.
- **Tool-level**: `add_meal` with same meal ID (deterministic) would fail duplicate-ID validation. `undo_last_meal` now requires explicit `meal_id` (not "last in array").

## Concurrent Modification Handling

When two different requests attempt to update the same daily log concurrently:
1. First request reads log (SHA = A), prepares change, stores pending operation with SHA = A.
2. Second request reads log (SHA = A), prepares change, stores pending operation with SHA = A.
3. First request confirms → tool re-reads log, SHA still A → applies change → new SHA = B.
4. Second request confirms → tool re-reads log, SHA = B (≠ A) → **rejects with `CONCURRENT_MODIFICATION` error** → agent asks user to re-review and confirm.

This prevents lost updates without requiring distributed locks.

## Future Extension Points

| Extension | Integration path |
|-----------|------------------|
| Multi-user | Per-user `logs/USER/YYYY-MM-DD.yaml`, separate profile, separate Telegram chat. |
| Conversation state (SQLite) | Dedicated n8n workflow for session/confirmation storage; agent tools read/write. |
| Meal photo vision | Existing photo-upload workflow calls LLM vision → extracts food items → proposes meal → agent confirms. |
| Scheduled nudges | Existing cron workflow sends meal reminders at configured times. |
| Export / backup | Read-only tool that streams `data.json` or all YAML. |
| Webhook fallback | If polling disabled, webhook trigger calls same agent workflow. |

## Open Questions

1. **Idempotency keys**: Should the Telegram message `message_id` be used, or a client-generated UUID stored in SQLite? **Designed: `chat_id:message_id` as key.**
2. **Confirmation timeout**: How long before a pending confirmation expires? (Current: 30 min in existing photo cleanup.) **Designed: 30 minutes, configurable.**
3. **Timezone handling**: `$now` in n8n determines log date and meal time. Workflow timezone must match user. Documented in n8n config.
4. **Meal ID generation scheme**: `meal_YYYYMMDD_NNN` (incremental per day) is simple; alternatives include UUIDv7 or hash of content. **Deferred to Phase 3.**
5. **Partial nutrition**: Tools should accept incomplete arrays (omit `calories`/`protein` for some items) per schema rules — builder defaults to zero.
6. **Legacy meal ID assignment**: First mutation on a legacy meal assigns it a deterministic ID. **Designed.**

## Non-Goals (this phase)

- Multi-agent handoff.
- Separate FitTrack API service.
- Database for daily logs (YAML remains source of truth).
- Real-time sync / WebSocket.
- User authentication / accounts beyond single Telegram chat.
- Implementation of SQLite tables for idempotency/confirmation state (designed only).
- Modification of the existing 68-node n8n workflow.