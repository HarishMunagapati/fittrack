# Telegram Daily Check-In Agent — Redesign Document

**Status:** Proposal (no code written yet). Source format decided: per-day YAML.
**Scope:** Add a Telegram bot as a new *input channel* for the existing static FitTrack site. The dashboard and logs page stay unchanged; the on-disk source format changes from markdown to per-day YAML (see §6).

---

## 1. Goal

A Telegram bot that:

1. Messages the owner once a day at a set time.
2. Collects the day's metrics through a short conversation (weight, water, macros, meals, steps, workouts, body/recovery, notes).
3. Writes them into `logs/YYYY-MM-DD.yaml` (photos go to `media/YYYY-MM-DD/`).
4. Regenerates `data.json` and `profile.json`, commits, and pushes.
5. Confirms back in chat with a summary and a link.

The static site remains read-only. The bot is the only new moving part.

---

## 2. Current architecture (as-is)

```
logs/2026-11-27.yaml  ──▶  build.py  ──▶  data.json
                                                │
                                                ▼
                                  index.html / logs.html
```

- Per-day YAML in `logs/` is the source of truth.
- `build.py` validates each file and aggregates it into `data.json`.
- `index.html` and `logs.html` render from `data.json` via `scripts.js`.
- `.github/workflows/deploy.yml` rebuilds on push and commits `data.json`.
- Entry is manual today: edit YAML → `python3 build.py` → push.

### 2.1 Done in Phase 0

- Regex parser (`update_data.py`) and `template.md` removed.
- Protein/steps fallback bugs gone with the parser.
- Nested `2026/Nov/27/` tree replaced by flat `logs/YYYY-MM-DD.yaml`.
- `logs.json` references removed from the workflow and README.
- Existing log migrated; `data.json` rebuilt from YAML.

---

## 3. Target architecture (to-be)

```
                     ┌─────────────────────────────┐
   daily crons ──────▶│  n8n workflow: fittrack      │
                     └──────────────┬──────────────┘
                                    │ sends prompt
                                    ▼
   Owner ◀────── Telegram ◀─── n8n (Telegram node, long polling)
     │                              │
     │ replies                      │ step-by-step wizard
     ▼                              ▼
   Conversation state  ◀────▶  SQLite (per chat, per day)
                                    │ all fields collected
                                    ▼
                          Log builder (YAML schema)
                                    │ writes
                                    ▼
                 logs/2026-11-27.yaml
                                    │
                                    ▼
                    build.py → data.json (+ .md view)
                                    │
                                    ▼
                       git add / commit / push
                                    │
                                    ▼
                     GitHub Actions (safety net) + static site
```

**n8n workflow diagram:**

```mermaid
flowchart LR
    C1["Cron 10:00"] --> S1["Telegram send<br/>breakfast prompt"]
    C2["Cron 13:00"] --> S2["Telegram send<br/>lunch prompt"]
    C3["Cron 19:00"] --> S3["Telegram send<br/>dinner prompt"]
    C4["Cron */40 min"] --> S4["Telegram send<br/>water reminder"]
    TG["Telegram trigger"] --> LLM["LLM vision<br/>(meal photo)"]
    LLM --> WR["Log writer webhook<br/>POST /write-log"]
    WR --> YAML["logs/YYYY-MM-DD.yaml"]
    YAML --> BUILD["build.py"]
    BUILD --> GIT["git add / commit / push"]
    GIT --> GH["GitHub Actions + static site"]
```

### Components

| Component | Responsibility | Suggested tech |
|-----------|----------------|----------------|
| Workflow engine | Proactive meal/water prompts, meal photo intake, log writes | `n8n` (self-hosted) |
| LLM vision | Extract food items + calories + protein from meal photos | GPT-4o / Claude / Gemini vision |
| Log writer | Serialize answers to per-day YAML | PyYAML (or stdlib JSON) |
| Build step | Validate YAML and aggregate to `data.json` | `build.py` (replaces `update_data.py`) |
| Git step | Commit and push | `subprocess.run(["git", ...])` |
| Config | Secrets and settings | Env vars / `.env` (not committed) |

One process, one file for state, no web framework, no database server.

---

## 4. Hosting decision

The bot must be reachable every day to send prompts and receive replies. With n8n the model is the same; only the runtime changes:

| Option | Pros | Cons | Fit |
|--------|------|------|-----|
| **A. Always-on small host** (VPS, Raspberry Pi, home server) | n8n runs here; direct git + filesystem access for the writer; no inbound port needed for Telegram polling | Machine must stay on | ✅ Recommended for v1 |
| **B. Serverless** (Cloudflare Worker, Vercel, Lambda) | No server to maintain | Needs public webhook; no local repo; must write via GitHub API; state in KV/DB | Phase 3 if no host |
| **C. GitHub Actions cron only** | Zero infra | Cannot receive replies; webhooks need a public endpoint | ❌ Not sufficient |
| **D. Laptop only** | Zero infra | Not reliably on at the check-in time | ❌ |

**Recommendation:** Option A, running n8n on the same always-on host. Telegram interaction goes through n8n's Telegram node (long polling), so there is no public URL to expose.

---

## 5. Interaction design

### 5.1 Proactive prompts (via n8n)

Two n8n workflows handle proactive nudges; replies flow Telegram trigger → wizard state machine → log-writer webhook, same as before.

**One workflow now:** `n8n/workflows/fittrack.json` — cron meal prompts + water reminder + Telegram→LLM→writer, all in a single workflow.

**Meal prompts — workflow `fittrack`** (cron nodes → Telegram send):

| Time | Prompt |
|------|--------|
| `0 10 * * *` | 🍳 Breakfast time — send your breakfast (`Breakfast \| oats, berries, honey \| 450`) or a photo. |
| `0 13 * * *` | 🍽️ Lunch time — send your lunch (`Lunch \| ... \| ...`) or a photo. |
| `0 19 * * *` | 🍽️ Dinner time — send your dinner (`Dinner \| ... \| ...`) or a photo. |

**Water reminder — workflow `fittrack`** (cron `*/40 * * * *` → Telegram send): 💧 hydration nudge every 40 minutes ("drink water / log intake").

Meal prompts land the user in the wizard's **MEALS** step (pipe line or Phase 2 photo intake); other prompts keep the standard step order.

### 5.2 Wizard steps

The deterministic text wizard (one question per message, in this order; every step accepts `/skip` and `/back`) drives the same YAML write path. In the n8n setup, the Telegram trigger node feeds the workflow that owns the current step; the state store is the same SQLite table (`wizard_state`) written by the workflow's log-writer webhook.

| Step | Question | Validation |
|------|----------|------------|
| 1 | Weight in kg? | float, 20–400 |
| 2 | Water in litres? | float, 0–15 |
| 3 | Macros — `protein g | carbs g | fat g` | three integers ≥ 0 |
| 4 | Meals — pipe line `Breakfast | oats, berries, honey | 450`, or **photo of the meal** | `category | items | kcal` |
| 5 | Total steps? | integer ≥ 0 |
| 6 | Workouts — `Running | 30 | moderate | 350` or `/skip` | `name | minutes | intensity | kcal` |
| 7 | Body & recovery — `body fat % | waist cm | sleep h | resting HR` or `/skip` | four optional numbers |
| 8 | Notes / mood? | free text, ≤ 500 chars |
| 9 | Confirm summary | yes / edit / cancel |

On **Confirm**, the workflow writes the file, runs the build, commits, and pushes.

### 5.3 Commands

| Command | Action |
|---------|--------|
| `/start` | Begin or resume today's log |
| `/today` | Show today's log status |
| `/skip` | Skip the current step (or the day) |
| `/back` | Previous step |
| `/cancel` | Abort without writing |
| `/status` | Last commit, last log date, pending state |

### 5.4 Rules

- **Idempotent:** if today's file already exists, ask *Update* / *View* / *Cancel* instead of overwriting.
- **Resumable:** state is stored after every step, so a restart mid-wizard does not lose answers.
- **One chat only:** ignore any chat not matching `TELEGRAM_CHAT_ID`.
- **No LLM in v1:** text meal parsing is deterministic (`|`-separated lines). Free-text meal parsing is Phase 2.

### 5.5 Meal photo intake (Phase 2, via n8n)

Telegram (n8n Telegram trigger) → LLM vision → HTTP Request → log-writer webhook.

1. User sends the meal photo (Telegram file lands in `media/<YYYY-MM-DD>/`).
2. n8n Telegram trigger node fires; LLM vision node extracts food items + calories + protein (per-item estimates).
3. n8n HTTP Request node POSTs the proposal to the log-writer webhook on the host (`POST /write-log`).
4. Writer replies/asks: if confidence is low, n8n's Telegram node asks the user for **confirmation / correction** (`✅ Looks right` / `✏️ <correction>`).
5. On confirm, the writer updates `logs/<YYYY-MM-DD>.yaml`, runs the build, commits.
6. User keeps the photo in `media/<YYYY-MM-DD>/` for reference.

The **clarification prompt is a feature, not a fallback**: the vision model should surface low-confidence items, and n8n must ask *before* the writer writes. This also sidesteps the old `protein: 150` misread class of bugs because estimates come from the image content, not from scraped text.

### 5.6 Missed prompts / silent days

- **Silence is safe.** Prompts are cron-driven and independent; if the user does not answer, nothing is written and the day simply stays unlogged (build and dashboard handle empty/zero values fine).
- **Late replies are routed correctly.** A prompt (e.g., the 19:00 dinner prompt) carries its meal tag; if the user replies later, the reply is routed to that step of the wizard (e.g., MEALS with `Dinner | ... | ...`).
- **No hard-fail state.** There is no "session expired" error path that blocks logging — `/start`, `/skip`, `/back`, `/cancel` always remain available.

Improvement for missed windows: the workflow should skip a meal prompt when a log for that day already exists (flag via the writer/state store), so proactive nudges don't double-log. Optional Phase 2: an end-of-day wrap-up prompt at `21:00` ("anything missed?").

### 5.7 Custom menu (optional)

Instead of free-form only, the Telegram chat can expose a custom menu via reply keyboards on the prompt sends:

| Button | Action |
|---|---|
| Log Breakfast | Send breakfast prompt (`C1`, cron 10:00 logic) |
| Log Lunch | Send lunch prompt (`C2`, cron 13:00 logic) |
| Log Dinner | Send dinner prompt (`C3`, cron 19:00 logic) |
| Log Water | Trigger/send water reminder (`C4`) |
| Status | Send wizard state / last log status |

Button presses reuse the same handlers as the cron-driven prompts, so the state machine and writer are unchanged.

---

## 6. Source format: markdown vs JSON vs YAML

**Decision: per-day YAML is the source of truth.** Markdown is no longer written or parsed.

### Why the calculus changed

Today markdown is written by hand, so human readability is the main job. Once a bot writes, the data is already structured before it touches disk. Serializing it to markdown and regex-parsing it back is a lossy round trip through a format not meant for machines. That round trip is exactly what produced the `protein: 150` bug (it read "150g" chicken) and the hardcoded `steps: 8423`.

Keeping markdown as the source also means two format definitions — `template.md` and `update_data.py` — must stay in sync forever.

### Options

| | Human edit | Bot write | Validation | Notes/prose | Git diffs | Deps |
|---|---|---|---|---|---|---|
| **Markdown** | ✅ great | ⚠️ write then re-parse | ❌ none | ✅ natural | ✅ readable | none |
| **JSON** | ❌ quotes/escapes | ✅ native | ✅ easy | ⚠️ `\n` escapes | ⚠️ noisy | stdlib |
| **YAML** | ✅ good | ✅ native | ✅ easy | ✅ block scalars | ✅ readable | PyYAML |

### Recommendation

- **Per-day YAML = source of truth.** Bot writes it; you can still hand-edit it; notes use block scalars.
- **`data.json` = build artifact.** The site keeps reading it unchanged.
- **No generated markdown.** `logs.html` and GitHub's YAML view cover browsing; nothing is parsed back.

```
logs/2026-11-27.yaml          # source of truth (bot writes, you may edit)
media/2026-11-27/             # optional photos for that day
data.json                     # aggregated artifact for the site
```

### Folder layout

The old `2026/Nov/27/2026-11-27.md` repeats the date in the path *and* the filename, so the parser walks three directory levels for no gain.

| Layout | Notes | Verdict |
|---|---|---|
| `2026/Nov/27/2026-11-27.yaml` | date repeated; images colocated | legacy |
| `logs/2026-11-27.yaml` + `media/2026-11-27/` | flat; ISO names sort chronologically; one glob | ✅ recommended |
| `logs/2026/2026-11-27.yaml` | one year folder; still flat inside | fine if you want year grouping |
| `logs/2026-11.yaml` (all days in one file) | every edit rewrites the month; bot and human edits collide | ❌ |
| `logs/2026/11/27/log.yaml` | date only in the path; the filename says nothing when opened | ❌ |

Why flat wins:

- Discovery is `sorted(glob("logs/*.yaml"))` — no nested walk.
- 365 files a year is nothing for git or the filesystem. Add a year folder later as a one-line glob change if you ever need it.
- Images still get a per-day home: `media/2026-11-27/breakfast.jpg`.
- The date inside the YAML is validated against the filename, and the path is never built from user input.

If you want zero date repetition, `logs/2026/11/27/` with `log.yaml` is the alternative — but you lose self-describing filenames for little benefit.

Pipeline: bot → YAML → `build.py` (validate + merge) → `data.json`. No regex.

If you want the absolute minimum change, per-day **JSON** works with the stdlib and no new dependency. YAML costs one small dependency (PyYAML) for much nicer hand-editing and notes.

`logs.html` already renders from `data.json`, so it needs no changes.

### Migration

Done: the one existing log is now `logs/2026-11-27.yaml`; the old folder tree is deleted.

---

## 7. Data contract

### 7.1 Source file (YAML)

Per-day YAML, written by the bot and safe to hand-edit:

```yaml
date: 2026-11-27
weight: 74.0
water: 2.5
calories: 1760
calories_target: 2000
protein: 132
protein_target: 133
carbs: 210
carbs_target: 358
fat: 58
fat_target: 73
steps: 8423
steps_goal: 10000
body_fat: 18.5
waist: 82
sleep_hours: 7.5
resting_hr: 58
meals:
  - category: Breakfast
    items: [Rolled Oats, Mixed Berries, Honey]
    portion: [1 cup, 1/2 cup, 1 tbsp]
    calories: [300, 100, 50]
    protein: [10, 1, 0]
  - category: Lunch
    items: [Grilled Chicken Breast, Mixed Greens, Olive Oil Dressing]
    portion: [150g, 2 cups, 1 tbsp]
    calories: [250, 50, 100]
    protein: [46, 2, 0]
workouts:
  - exercise: Running
    duration: 30
    intensity: Moderate pace (9.5 km/h)
    calories: 350
notes: |
  Mood: High
  Hit all workout targets today.
```

Targets are optional. `build.py` fills any missing `*_target` from `profile.yaml`
(TDEE, protein, carbs, fat, water) and computes `profile.json`.

Path rule (derived only from the date, never from user input):

```
logs/{YYYY-MM-DD}.yaml
```

Example: `logs/2026-11-27.yaml`. Photos, if any, go in `media/2026-11-27/`.

### 7.2 State store (SQLite)

```sql
CREATE TABLE session (
  chat_id   INTEGER PRIMARY KEY,
  log_date  TEXT NOT NULL,
  step      TEXT NOT NULL,
  payload   TEXT NOT NULL,   -- JSON of answers so far
  updated   TEXT NOT NULL
);
```

One row per chat. Reset on confirm, cancel, or date change.

### 7.3 Configuration (env)

| Var | Purpose |
|-----|---------|
| `TELEGRAM_BOT_TOKEN` | Bot token from BotFather |
| `TELEGRAM_CHAT_ID` | Owner's chat id (whitelist) |
| `CHECKIN_TIME` | Daily prompt time, e.g. `21:00` |
| `TZ` | Timezone, e.g. `Asia/Kolkata` |
| `REPO_DIR` | Path to the git checkout |
| `GIT_BRANCH` | Branch to push, e.g. `main` |
| `DRY_RUN` | If `1`, write files but do not commit/push |

Secrets live in the host's environment or a git-ignored `.env`. Never commit the token.

---

## 8. Write and deploy pipeline

Single writer rule: **the log writer is the only automated writer.** The GitHub Action stays as a safety net for manual pushes.

Order of operations on confirm (n8n workflow → log-writer webhook):
1. Log writer receives the confirmed answers from the n8n workflow.
2. `git pull --rebase` (avoid conflicts with a manual edit).
3. Write `logs/YYYY-MM-DD.yaml` from the validated answers.
4. Run `python3 build.py` (validate YAML → `data.json` + `profile.json`).
5. If the build reports validation errors → do **not** commit; tell the user.
6. `git add logs/ data.json profile.json` (add `media/` when photos exist).
7. `git commit -m "feat(log): 2026-11-27 via telegram [skip ci]"`.
8. `git push`.
9. Reply with the summary and the dashboard link.

Notes:

- No write-then-regex-parse round trip. The workflow's structured answers go straight to YAML; `build.py` reads YAML with a real parser, so `protein: 150` from "150g" chicken cannot happen again.
- `[skip ci]` stops the Action from re-running the same build and racing the writer.
- The Action now commits `data.json` + `profile.json`; `logs.json` is gone (issue #3 fixed).
- If the push fails, keep the local commit and retry with backoff; notify the user once.
- No markdown view is generated. `logs.html` already renders every entry; GitHub renders YAML readably.
- The n8n workflow lives in the repo (`n8n/workflows/fittrack.json`) and calls the writer via a local webhook (`POST /write-log`).
- **Git credentials:** the workflow does not push to git itself. The log writer (running on the host) holds the git remote URL and credentials (deploy key or PAT) and performs `git add` / commit / push. n8n only triggers the writer via HTTP.

---

## 9. Security and privacy

| Risk | Control |
|------|---------|
| Stranger messages the bot | Whitelist `TELEGRAM_CHAT_ID`; ignore all others |
| Token leak | Env var / host secret; `.env` in `.gitignore` |
| Path traversal via input | Path is built only from the parsed date |
| Huge or malformed input | Length caps and numeric range checks per step |
| Photo spam | Optional; size cap and only inside `media/<date>/` |
| Git credentials | Deploy key or scoped PAT on the host only |

The bot holds repo write access, so treat the host as sensitive. No public webhook in v1 means no inbound port to expose.

---

## 10. Failure modes

| Failure | Behaviour |
|---------|-----------|
| Host offline at check-in time | Prompt sends late on restart; `/today` still works |
| Parser error | No commit; bot reports the failing field |
| Git push rejected | Local commit kept; retry 3× with backoff; notify |
| User abandons mid-wizard | State persists; `/start` resumes |
| Duplicate day | Prompt to update instead of overwrite |
| Bot restart | State in SQLite survives |

---

## 11. Phased plan

**Phase 0 — done**
- Converted the log to `logs/2026-11-27.yaml`.
- `build.py` globs `logs/*.yaml`, validates, and writes `data.json` + `profile.json`.
- Workflow and README updated; parser, template, and `logs.json` references removed.

**Phase 1 — MVP bot**
- n8n workflow instead of the Python bot: single workflow `fittrack` with meal-time prompts (breakfast/lunch/dinner crons), water reminder (`*/40` cron), deterministic text wizard, + meal photo intake (Phase 2 prep).
- Workflow engine `n8n` (self-hosted), log writer webhook, build step, git step — **one workflow, commits to git on every update via the log writer**.
- Missed prompts / silent days: cron-driven, late replies routed by meal tag, no hard-fail state; optional skip-if-logged and end-of-day wrap-up (Phase 2).
- `/skip`, `/back`, `/cancel`, `/status`, confirm → write → build → push.

**Phase 2 — quality of life**
- Photo upload into `media/<date>/`.
- Vision-based meal logging: Telegram photo → n8n → image model → proposed per-item calories/protein → user confirms/corrects → YAML meal entry.
- Edit a single field after confirm.
- Free-text meal parsing (optional LLM, off by default).
- Weekly summary message (avg calories, weight trend).

**Phase 3 — no-host option**
- Webhook deployment on serverless + GitHub API writes, only if no always-on host is available.

---

## 12. Non-goals

- No web input forms; per-day YAML stays the source of truth.
- No multi-user support.
- No database server; SQLite is enough.
- No LLM dependency in v1 (deterministic text wizard; vision LLM arrives in Phase 2).
- No change to the dashboard's read-only design.

---

## 13. Decisions needed

1. **Source format:** per-day YAML — **decided**.
2. **Host:** always-on machine (recommended) or serverless?
3. **Interaction:** step-by-step wizard (recommended) or one structured message?
4. **Timezone and check-in time:** default `Asia/Kolkata`, `21:00`?
5. **Commit target:** push straight to `main` or a `bot/` branch?
6. **Bot runtime:** n8n workflows (decided) instead of `python-telegram-bot`.

Once 2–5 are settled, Phase 0 + Phase 1 is a small, self-contained build: one SQLite state table, one log writer, one n8n workflow, one env file.
