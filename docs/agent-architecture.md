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
- Are stateless; mutating tools are made idempotent by a mandatory request key and SHA-based concurrency control.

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
| Idempotency | Claim the mandatory `<chat_id>:<message_id>` key before executing; replay completed results; reject conflicts. |
| GitHub read | Fetch current `logs/YYYY-MM-DD.yaml` and its SHA (and `profile.yaml` if needed). |
| Deterministic mutation | Apply the requested change to the parsed YAML object. |
| Calculation | Recompute meal totals, day totals, net calories. |
| GitHub write | Commit updated YAML (single commit per tool invocation) using the SHA from the read. |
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

- **Read**: `Get File` node → capture content **and SHA** → parse YAML in Code node.
- **Modify**: Code node mutates the parsed object (adds/edits/deletes meal, updates fields).
- **Validate**: Code node runs same validation logic as `build.py` (portable subset).
- **Write**: `Update File` node with the SHA from the read and a commit message. A SHA-less overwrite of an existing file is forbidden.
- **Concurrency**: Every read-modify-write is protected by the GitHub file SHA (optimistic concurrency). A global production execution limit (`N8N_CONCURRENCY_PRODUCTION_LIMIT=1`) is an additional safeguard only; it never replaces SHA checking.

## Deterministic Validation

- Tools replicate the subset of `build.py` validation relevant to their mutation (meal ID uniqueness, array lengths, non-negative integers, boolean/fraction rejection for integer fields).
- Shared validation Code node (`Validate Daily Log`) called by mutating tools before write.
- If validation fails, tool returns error; agent surfaces to user — **no partial write**.

## Meal ID Strategy

- **New meals:** `meal_<ULID>` generated by workflow code, never by the LLM, and checked against the latest daily YAML before commit.
- **Retries:** the idempotency result stores the original meal ID, so a replayed request never generates a second ID.
- **Legacy meals:** historical meals without IDs remain valid and are not migrated. The agent resolves the target by category/time with explicit user confirmation and passes `meal_id: "legacy:<index>"`; the first successful mutation assigns a fresh ULID in the same commit.
- **Ambiguity:** if more than one meal matches, the agent asks the user to choose; it never guesses.

## Confirmation Handling (Deterministic Lifecycle)

The LLM is **not** the enforcement mechanism for destructive-operation confirmation. A deterministic pending-operation lifecycle runs at the tool/workflow level:

| Step | Description |
|------|-------------|
| 1. Read | Read the current daily log from GitHub and keep its SHA. |
| 2. Prepare | Prepare and validate the proposed change (diff). |
| 3. Generate ID | Generate a unique pending operation ID (`op_<ULID>`). |
| 4. Store | Store `chat_id`, `date`, `type`, `target_id`, `payload`, `payload_hash`, `github_sha`, `expires_at`, `status`. |
| 5. Present | Agent presents the proposed change with the operation ID. |
| 6. Confirm | Accept only a reply that matches the operation ID and the same `chat_id`, before expiry, and not previously consumed. |
| 7. Recheck | Re-read the file and compare the fresh SHA with the stored `github_sha`. |
| 8. Apply/Reject | Apply through the mutating tool (which claims its idempotency key) only if the SHA and target still match; otherwise reject with `CONCURRENT_MODIFICATION`. |
| 9. Complete | Mark the pending operation completed, expired, or cancelled. It is single-use. |

Confirmation and idempotency are separate: `pending_operations` records approval of a proposed diff; `idempotency` records execution attempts. The confirmation reply is a new Telegram message, so it carries a new idempotency key.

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

**State storage (Phase 3):** SQLite table `pending_operations (id TEXT PRIMARY KEY, chat_id TEXT, date TEXT, type TEXT, target_id TEXT, payload JSON, payload_hash TEXT, github_sha TEXT, expires_at TIMESTAMP, status TEXT)`.

## Error Handling

| Error source | Agent response |
|--------------|----------------|
| Tool validation error | "I couldn't log that: {specific reason}. Please check …" |
| GitHub 404 | "That day's log doesn't exist yet." |
| GitHub SHA conflict (409/422) | "The log changed since you confirmed. Please review and confirm again." |
| GitHub timeout/5xx after write | Reconcile before retrying; never blind-retry a possibly-applied commit. |
| LLM tool-call malformed | "I misunderstood. Could you rephrase?" |
| Build validation failure (post-commit) | Next `build.py` run catches it; agent not involved. |
| Confirmation expired | "Confirmation expired. Please re-request the action." |
| Idempotency conflict | "That request was already used for a different change. Please send a new message." |

## Idempotency

Idempotency is mandatory for every Telegram-triggered mutation; read-only tools are exempt.

- Key: `<chat_id>:<message_id>` derived by the workflow wrapper. The LLM never generates it.
- SQLite table (Phase 3):

```sql
CREATE TABLE idempotency (
  idempotency_key TEXT PRIMARY KEY,
  operation_type  TEXT NOT NULL,
  payload_hash    TEXT NOT NULL,
  status          TEXT NOT NULL CHECK (status IN ('in_progress', 'completed', 'failed', 'ambiguous')),
  result_json     TEXT,
  created_at      TEXT NOT NULL,
  completed_at    TEXT
);
```

- Same key + same payload hash with status `completed` → return stored `result_json`; never execute again.
- Same key + different payload/operation → `IDEMPOTENCY_CONFLICT`.
- `in_progress` → reject concurrent execution (`OPERATION_IN_PROGRESS`); an expired lease is reconciled, not stolen.
- `completed` → replay only.
- `failed` → retry only after confirming GitHub shows the operation was not applied; same payload only.
- `ambiguous` (timeout/5xx with unknown commit outcome) → reconcile against GitHub before any retry.
- `update_id` deduplication and the single execution limit remain useful but are **not** idempotency.

## Concurrent Modification Handling

Every read-modify-write follows the same optimistic-concurrency process:

1. Read the current YAML and SHA.
2. Validate the requested operation.
3. Prepare the updated YAML.
4. Commit with the SHA from the read.
5. On conflict, reread the latest YAML and SHA.
6. Reconcile the intended operation against the new content (target exists, approved diff still matches, no silent overwrite).
7. Retry only if it remains safe, using the new SHA.
8. Otherwise return `CONCURRENT_MODIFICATION` and require user intervention or renewed confirmation.

**Example:** two requests read SHA `A` for the same day — one adds a meal, one logs water.

1. Water commits first → SHA becomes `B`.
2. The meal commit with SHA `A` is rejected.
3. The meal tool rereads, verifies the water change does not affect the meal, and retries with SHA `B`. Both changes survive.

If both requests modified the same meal or field, reconciliation fails and the second request is returned as a conflict rather than overwriting.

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

1. **Idempotency keys**: Should the Telegram message `message_id` be used, or a client-generated UUID stored in SQLite? **Resolved: mandatory `<chat_id>:<message_id>` key, derived by the workflow wrapper.**
2. **Confirmation timeout**: How long before a pending confirmation expires? (Current: 30 min in existing photo cleanup.) **Designed: 30 minutes, configurable.**
3. **Timezone handling**: `$now` in n8n determines log date and meal time. Workflow timezone must match user. Documented in n8n config.
4. **Meal ID generation scheme**: Sequential `meal_YYYYMMDD_NNN` collides when meals are deleted. **Resolved: `meal_<ULID>` generated by workflow code, validated against the latest daily YAML, reused on retry. No historical migration.**
5. **Partial nutrition**: Tools should accept incomplete arrays (omit `calories`/`protein` for some items) per schema rules — builder defaults to zero.
6. **Legacy meal ID assignment**: First successful mutation on a legacy meal assigns it a `meal_<ULID>` in the same commit. **Designed.**

## Non-Goals (this phase)

- Multi-agent handoff.
- Separate FitTrack API service.
- Database for daily logs (YAML remains source of truth).
- Real-time sync / WebSocket.
- User authentication / accounts beyond single Telegram chat.
- Implementation of SQLite tables for idempotency/confirmation state (designed only).
- Modification of the existing 68-node n8n workflow.