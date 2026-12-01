# FitTrack 🏋️‍♂️📊

A lightweight, static fitness and nutrition dashboard built on a **local-first YAML workflow**. One small YAML file per day is the source of truth; `build.py` turns it into `data.json` and `profile.json`, which the dashboard and logs page read. No frameworks, no backend, no database.

---

## 🌟 Features

- **Per-day YAML logs:** `logs/YYYY-MM-DD.yaml` holds weight, calories, macros, water, steps, body metrics, sleep, workouts, and notes.
- **Profile-driven targets:** `profile.yaml` supplies height, age, sex, and activity level; `build.py` computes TDEE, protein/carbs/fat/water targets, BMI, and the healthy weight range into `profile.json`.
- **Dashboard (`index.html`):** cards for calories (achieved, target, difference, net after workouts), macros with % of target and 7-day average, steps/workouts, body trends, adherence, streaks, and the last 7 days. One global time range (Today / Week / Month / All Time / custom dates).
- **Daily logs (`logs.html`):** every entry rendered as tables with a month filter and full-text search.
- **Two analytics charts:** weight + calories on separate axes, and protein/water/steps as % of target, each with series toggles and hover tooltips.
- **Light/dark mode** persisted in `localStorage`.
- **Automated build:** GitHub Actions rebuilds `data.json` and `profile.json` whenever `logs/` or `profile.yaml` changes.

---

## 📂 Project structure

```text
site-hfitness/
├── logs/
│   └── 2026-11-27.yaml        # source of truth (one file per day)
├── media/
│   └── 2026-11-27/            # optional photos for that day
├── profile.yaml               # height, age, sex, activity level
├── build.py                   # logs/*.yaml + profile.yaml → data.json + profile.json
├── data.json                  # build artifact read by the site
├── profile.json               # computed TDEE, targets, BMI, healthy range
├── index.html                 # dashboard
├── logs.html                  # tabular daily logs with filter/search
├── styles.css                 # theme-aware styles
├── scripts.js                 # dashboard logic and charts
├── docs/
│   ├── telegram-agent-redesign.md
│   └── ui-review.md
└── .github/workflows/deploy.yml
```

---

## 🚀 Run locally

```bash
pip install -r requirements.txt
python3 build.py
python3 -m http.server 8081
```

### Telegram bot (via n8n)

The check-in bot runs as **n8n workflows** (Telegram polling + LLM vision for meal photos), not as Python.

```bash
# on the always-on host
docker run ... n8n
# or: n8n start
```

- n8n workflow: `fittrack` (cron meal nudges + Telegram polling listener + LLM vision + GitHub API log writer), exported as JSON in `n8n/workflows/fittrack.json`.
- Polling, not webhooks: a seconds-based schedule calls Telegram `getUpdates` (offset kept in workflow static data), so it works behind a firewall with no public HTTPS URL. Set `POLL_SECONDS` (default 10) to trade latency for load; it must divide 60 evenly (`1, 2, 3, 4, 5, 6, 10, 12, 15, 20, 30`) so the interval has no short gap at the minute boundary — any other value fails at publish with "Invalid cron expression". The trigger expression is evaluated when the workflow is published, so re-publish after changing it. At 10 s that is ~8,640 executions/day, so keep `EXECUTIONS_DATA_SAVE_ON_SUCCESS=none` and `EXECUTIONS_DATA_PRUNE=true` with a short `EXECUTIONS_DATA_MAX_AGE` (hours) if the executions table grows too fast.
- Log writing is serverless: n8n fetches `logs/YYYY-MM-DD.yaml` from GitHub, appends the meal, and commits/pushes through the GitHub API. No host webhook or local git.
- Every meal from one poll is merged into a **single commit**, so two meals logged in the same minute cannot overwrite each other. A failed write is retried with the same snapshot, and a create that timed out after succeeding falls back to an edit, so it cannot duplicate the meal.
- Each meal entry stores a `time` (auto, or typed as a `HH:mm | Name | Cals | Prot` prefix).
- Meal photos are uploaded to `media/YYYY-MM-DD/` through the GitHub API and linked from the meal's `image` field; the Logs page shows a thumbnail.
- Send a photo any time: the category is inferred from the clock (Breakfast before 11:00, Lunch before 15:00, Dinner before 21:00, else Snack). Correct it at the confirmation with `No | Category | Name | Cals | Prot`.
- `/today` returns today's meal count, calories, and protein. `/undo` removes the last meal from today's log (one per `/undo`, including several in one poll) and deletes its photo.
- Water reminders fire at 11:00, 15:00, and 20:00 in the workflow timezone.
- Workflow config is hardcoded directly in the n8n workflow JSON (no env vars, no n8n Variables, no docker env): `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, `GITHUB_OWNER`, `GITHUB_REPO`, `GITHUB_PAT`, `FREELLMAPI_URL`, `LLM_MODEL`, `POLL_SECONDS` (default 10, a divisor of 60; cron guard `60 % N === 0`).
- Credentials: bind a Telegram API credential to the Telegram nodes and a GitHub API credential to the GitHub nodes.
- Set the n8n instance/workflow timezone (`GENERIC_TIMEZONE` or workflow settings) to your local zone. `$now` decides both the log date and the meal time.
- Run one production execution at a time (`N8N_CONCURRENCY_PRODUCTION_LIMIT=1`; in queue mode, one worker or the limit on every worker) so the poll and the hourly photo sweep never overlap. Overlapping polls can process the same Telegram update, and the later write can overwrite the earlier meal.
- If the bot previously used a webhook, delete it before polling or `getUpdates` returns `409 Conflict`: `curl "https://api.telegram.org/bot<TOKEN>/deleteWebhook"`.
- Register the command list once so `/menu`, `/today`, `/undo`, and `/help` appear in Telegram: run the **Set Bot Commands** manual trigger in the workflow (or call `setMyCommands` yourself).
- Meal photos are committed to this repo. If the repo is public, the photos are public too — use a private repo or skip photo intake.
- A photo is uploaded as soon as vision runs. If you abandon the confirmation (send `/menu`, start another meal, or go quiet for 30 minutes), the image is deleted — checked on the next message and by an hourly sweep.

See [`docs/telegram-agent-redesign.md`](docs/telegram-agent-redesign.md) for the full n8n-based design and [`docs/workflow-diagram.md`](docs/workflow-diagram.md) for the node-by-node workflow diagram.

- Dashboard: <http://localhost:8081/index.html>
- Daily logs: <http://localhost:8081/logs.html>

`build.py` validates every file and exits non-zero without touching `data.json` or `profile.json` if something is wrong.

---

## 📝 Add a daily log

1. Copy `logs/2026-11-27.yaml` to `logs/YYYY-MM-DD.yaml` (the filename must match `date`).
2. Fill in what you tracked. Omitted fields default to `0` / the computed targets.
3. Run `python3 build.py`.
4. Commit and push `logs/`, `media/`, `data.json`, and `profile.json`.

### YAML fields

| Field | Type | Default |
|---|---|---|
| `date` | `YYYY-MM-DD` | required, must match filename |
| `weight` | kg | `0` (not logged) |
| `water` / `water_target` | litres | `0` / computed from weight |
| `calories` / `calories_target` | kcal | sum of meals / computed TDEE |
| `protein` / `protein_target` | g | sum of meals / computed |
| `carbs` / `carbs_target` | g | `0` / computed |
| `fat` / `fat_target` | g | `0` / computed |
| `steps` / `steps_goal` | count | `0` / `10000` |
| `body_fat` | percent | `0` (not logged) |
| `waist` | cm | `0` (not logged) |
| `sleep_hours` | hours | `0` (not logged) |
| `resting_hr` | bpm | `0` (not logged) |
| `meals` | list of meals with `category`, `items`, `portion`, `calories`, `protein` and optional `id` | `[]` |
| `activities` | list of `{metric, achieved, target, details}` | generated Steps row |
| `workouts` | list of `{exercise, duration, intensity, calories}` | `[]` |
| `notes` | text | `""` |

Meal IDs must be unique non-empty strings within a day; legacy meals without IDs are unchanged. For food items, an omitted `portion` defaults to an empty string and omitted `calories` or `protein` default to zero. Scalar and parallel-array forms remain supported. Once present, an array must match the food-item count, including explicitly empty arrays when foods exist. Nutrition entries must be non-negative integers, not booleans.

Edit `profile.yaml` to change the computed targets:

```yaml
height_cm: 175
age: 30
sex: male                  # male | female
activity_level: moderate   # sedentary | light | moderate | active | very_active
```

---

## ☁️ Deployment

Push to `main`. `.github/workflows/deploy.yml` runs `build.py` and commits the regenerated `data.json` and `profile.json` with `[skip ci]`. Serve the repository root as a static site.

---

## 🤖 Telegram check-in (planned)

See [`docs/telegram-agent-redesign.md`](docs/telegram-agent-redesign.md) for the bot design that will write these YAML files for you.

---

## 📐 Phase 2: Agent Architecture & Contract (Documented)

The AI-agent-driven meal management layer is specified in three documents. No implementation yet — this is the contract for the next phase.

| Document | Purpose |
|----------|---------|
| [`SCHEMA.md`](SCHEMA.md) | Canonical YAML daily-log schema: field types, defaults, validation rules, meal ID behaviour, missing vs. empty arrays. |
| [`docs/agent-architecture.md`](docs/agent-architecture.md) | System architecture: Telegram → n8n Manager Agent → reusable workflow tools → GitHub YAML → build.py → website. Responsibilities, boundaries, FreeLLMAPI integration, concurrency, confirmations, error handling. |
| [`docs/agent-tools.md`](docs/agent-tools.md) | 11 tool specifications with JSON schemas, validation rules, GitHub read/write behaviour, confirmations, idempotency, and examples: `get_daily_log`, `add_meal`, `edit_meal`, `delete_meal`, `undo_last_meal`, `log_water`, `update_metrics`, `add_workout`, `get_summary`, `get_history`, `get_calendar`. |
| [`docs/telegram-examples.md`](docs/telegram-examples.md) | Realistic interaction flows showing user input, agent interpretation, tool calls, tool results, and bot replies for common and edge cases. |

### Templates
- [`templates/daily-log.yaml`](templates/daily-log.yaml) — blank template with comments.
- [`templates/sample-daily-log.yaml`](templates/sample-daily-log.yaml) — complete example that passes current validation.

### How it works
1. User messages Telegram bot.
2. n8n Manager Agent (LangChain + FreeLLMAPI) classifies intent and extracts structured parameters.
3. Agent calls the appropriate **reusable n8n workflow tool** (sub-workflow via `toolWorkflow`).
4. Tool reads `logs/YYYY-MM-DD.yaml` from GitHub, validates input, mutates the parsed YAML, re-validates, writes back (single commit).
5. GitHub Actions runs `build.py` → regenerates `data.json`/`profile.json` → website updates automatically.
6. Tool returns structured result; agent composes user-facing reply.

### Key design decisions
- **Single manager agent**, not a multi-agent swarm.
- **Deterministic tools** (Code nodes) do all validation and calculation; LLM only decides *which* tool and *with what parameters*.
- **Meal IDs** are stable ULIDs (`meal_<ULID>`) generated by workflow code, not the LLM. Historical meals without IDs remain valid.
- **GitHub YAML remains source of truth**; no separate database or API.
- **Confirmations required** for destructive actions (edit, delete, undo).
- **Atomic output writes** in `build.py` (temp files → replace) prevent partial JSON corruption.
