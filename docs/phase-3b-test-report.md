# Phase 3B Test Report

**Scope:** four read-only tool sub-workflows (`get_daily_log`, `get_summary`, `get_history`, `get_calendar`) built on the Phase 3A infrastructure.
**Date:** 2026-12-01
**Status:** implemented and locally verified; **not deployed and not tested against live GitHub**.

## Artifacts

| Artifact | Purpose |
|----------|---------|
| `n8n/workflows/fittrack_get_daily_log.json` | `FT - get daily_log` — file read → YAML parse → camelCase builder entry |
| `n8n/workflows/fittrack_get_summary.json` | `FT - get summary` — single-day deterministic summary with profile target fallback |
| `n8n/workflows/fittrack_get_history.json` | `FT - get history` — list → select → per-date loop → compact summaries + warnings |
| `n8n/workflows/fittrack_get_calendar.json` | `FT - get calendar` — list → year/month select → per-date loop → compact summaries |
| `docs/workflow-get-daily-log.md` | get_daily_log contract and configuration |
| `docs/workflow-get-summary.md` | get_summary contract and configuration |
| `docs/workflow-get-history.md` | get_history contract and configuration |
| `docs/workflow-get-calendar.md` | get_calendar contract and configuration |
| `tests/phase3b_harness.mjs` | Executes the exported Code nodes with mock inputs |
| `tests/test_phase3b.py` | Export structure, loop wiring, secret, docs and harness checks |

The existing 68-node `n8n/workflows/fittrack.json`, historical logs, website code, generated JSON (`data.json`, `profile.json`), `.env`, `fittrack.json` and `update_env.py` were not modified.

## Environment

| Item | Value |
|------|-------|
| n8n | `n8nio/n8n:2.45.7` (Docker), isolated `N8N_USER_FOLDER` under `/tmp` |
| Code node runtime (import/harness) | Node.js 26.12.1 inside the n8n image; host Node.js v22.23.5 for `tests/phase3b_harness.mjs` |
| YAML cross-check | `data.json` / `profile.yaml` ground truth from `build.py` |
| Credentials | None available in the isolated instance; no secret was read or used |

## Results

### 1. Code-node harness — 57/57

Harness: `node tests/phase3b_harness.mjs` (host Node v22) or through the n8n image.

Covered:

- **get_daily_log transform vs `build.py`:** the camelCase entry produced from `logs/2026-11-27.yaml` matches the `data.json` entry field-for-field (`date`, `weight`, `calories`, `protein`, `carbs`, `fat`, `water`, `steps`, `bodyFat`, `waist`, `sleepHours`, `restingHr`, `workoutCalories`, `netCalories`, meal/workout counts); `netCalories = calories − workoutCalories`; camelCase target keys present.
- **get_summary compute:** `net_calories`, `meal_count`, `workout_count`, `weight`, profile-resolved `calories_target`; explicit-zero target falls back to the profile target for calories and protein.
- **get_history:** prepare emits a list request; select keeps the most-recent `limit`, filters by range, ignores non-YAML files; entry handles success and failure (warning); aggregate counts days/warnings, sorts, reports `total_matched`; empty directory emits the sentinel and aggregates to empty.
- **get_calendar:** prepare; leap-month select keeps `2024-02-01`/`2024-02-29` and excludes other months/years; entry fields; aggregate; empty-month sentinel.
- **Input validation:** history rejects bad date, `limit` 0, reversed range; calendar rejects month 13; summary rejects an invalid day.

Result: `PASS 57  FAIL 0`.

### 2. Workflow export/import — 4/4

Command: `n8n import:workflow --separate --input=/workflows` in an isolated `n8nio/n8n:2.45.7` container.

Result: `Successfully imported 4 workflows.` The SplitInBatches loop wiring (loop-back into the split node, done branch into the aggregate) imports cleanly.

### 3. Repository test suite — 84/84

`python3 -m unittest discover -s tests` — 84 tests, all passed (76 Phase 3A + 8 Phase 3B).

The Phase 3A harness URL assertions were updated to include the new `per_page=100` query parameter on the Contents API read URL (an intentional Phase 3B interface change for directory listing limits).

## What was not tested

- **Live GitHub API / real n8n execution of the four tools.** No credential was available in the throwaway state directories, and no secret was read. The tools were verified by import plus the Code-node harness, not by an end-to-end run against GitHub.
- **Agent/tool registration.** The four workflows are not yet registered as `toolWorkflow` tools on an AI Agent; that is deferred.
- **Multi-page directory listings.** The list request is capped at `per_page=100` and is not paginated; repositories with more than 100 log files are not fully enumerated.
- **Production n8n instance.** All import/execution used throwaway containers and states.

## Known limitations

- **get_history / get_calendar targets** come from each log as stored; the profile-derived target fallback lives only in `get_summary`. A day with no stored target shows `0` in history/calendar output.
- **get_summary target weight** uses the requested day's weight (or `70` when unrecorded), not the cross-log latest weight used by `build.py`. This is a minor, documented deviation.
- **Pagination** is bounded at 100 directory entries (see above).
- **Placeholder workflow IDs.** Execute Workflow nodes carry placeholder `workflowId` values; the real IDs must be set after import (see the tool docs and `workflow-migration.md`).

## Reproduction

```bash
# Static/structural + Code-node harness (host Node)
python3 -m unittest discover -s tests

# Code-node harness alone
node tests/phase3b_harness.mjs

# Import check
docker run --rm -v "$PWD/n8n/workflows":/workflows:ro --entrypoint n8n n8nio/n8n:2.45.7 \
  import:workflow --separate --input=/workflows
```

Manual installation steps are in [workflow-migration.md](workflow-migration.md#manual-n8n-configuration-phase-3b).