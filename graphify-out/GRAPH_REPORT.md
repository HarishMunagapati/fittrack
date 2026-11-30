# Graph Report - site-hfitness  (2026-11-30)

## Corpus Check
- 26 files · ~36,162 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .css 1)

## Summary
- 549 nodes · 682 edges · 27 communities (22 shown, 5 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `5ba83452`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Telegram Daily Check-In Agent — Redesign Document
- 2026-11-27.yaml
- scripts.js
- AGENTS.md
- UI Review — FitTrack Dashboard
- WorkflowTests
- FitTrack Agent Tool Specifications
- deploy.yml
- test_build.py
- FitTrack Telegram Interaction Examples
- 2026-11-29.yaml
- BuildTests
- AtomicBuildTests
- 2026-11-28.yaml
- daily-log.yaml
- sample-daily-log.yaml
- FitTrack AI Agent Architecture
- FitTrack 🏋️‍♂️📊
- FitTrack Daily Log Schema
- 2. add_meal
- 4. delete_meal
- 5. undo_last_meal
- 6. log_water
- 8. add_workout
- 9. get_summary
- 11. get_calendar

## God Nodes (most connected - your core abstractions)
1. `BuildTests` - 29 edges
2. `FitTrack Telegram Interaction Examples` - 18 edges
3. `FitTrack AI Agent Architecture` - 15 edges
4. `FitTrack Agent Tool Specifications` - 15 edges
5. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
6. `write_outputs()` - 12 edges
7. `renderAll()` - 12 edges
8. `FitTrack Daily Log Schema` - 11 edges
9. `AtomicBuildTests` - 11 edges
10. `1. get_daily_log` - 10 edges

## Surprising Connections (you probably didn't know these)
- `FitTrack Daily Log Schema` --references--> `parse()`  [EXTRACTED]
  SCHEMA.md → build.py

## Import Cycles
- None detected.

## Communities (27 total, 5 thin omitted)

### Community 0 - "Telegram Daily Check-In Agent — Redesign Document"
Cohesion: 0.06
Nodes (31): 10. Failure modes, 11. Phased plan, 12. Non-goals, 13. Decisions needed, 1. Goal, 2.1 Done in Phase 0, 2. Current architecture (as-is), 3. Target architecture (to-be) (+23 more)

### Community 1 - "2026-11-27.yaml"
Cohesion: 0.06
Nodes (32): activities, achieved, metric, target, body_fat, calories, calories_target, carbs (+24 more)

### Community 2 - "scripts.js"
Cohesion: 0.10
Nodes (43): activeData, activeGraphData, adherencePointCache, adherenceVisibility, applyCustomRange(), avg(), chartPointCache, cssVar() (+35 more)

### Community 5 - "UI Review — FitTrack Dashboard"
Cohesion: 0.33
Nodes (5): P0 — correctness (fix first), P1 — chart and layout, P2 — metrics to add, Suggested order, UI Review — FitTrack Dashboard

### Community 7 - "FitTrack Agent Tool Specifications"
Cohesion: 0.05
Nodes (43): 10. get_history, 1. get_daily_log, 3. edit_meal, 7. update_metrics, Common Conventions, Confirmation, Confirmation, Confirmation (+35 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "test_build.py"
Cohesion: 0.08
Nodes (15): compute_profile(), load_profile(), main(), meal_items(), meal_time(), number(), parse(), sum_workout_calories() (+7 more)

### Community 10 - "FitTrack Telegram Interaction Examples"
Cohesion: 0.06
Nodes (25): 10. Ambiguous Request → Clarification, 11. Destructive Action Requiring Confirmation, 12. Duplicate Message / Retry Handling, 13. Photo Meal (Future Vision), 14. Custom Date Range Summary, 15. Edit Legacy Meal (No ID), 1. Adding Breakfast, 2. Adding a Meal with Incomplete Nutrition (+17 more)

### Community 11 - "2026-11-29.yaml"
Cohesion: 0.07
Nodes (26): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+18 more)

### Community 14 - "2026-11-28.yaml"
Cohesion: 0.10
Nodes (20): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+12 more)

### Community 15 - "daily-log.yaml"
Cohesion: 0.05
Nodes (39): activities, achieved, details, metric, target, body_fat, calories, calories_target (+31 more)

### Community 16 - "sample-daily-log.yaml"
Cohesion: 0.05
Nodes (39): activities, achieved, details, metric, target, body_fat, calories, calories_target (+31 more)

### Community 17 - "FitTrack AI Agent Architecture"
Cohesion: 0.09
Nodes (22): 1. Telegram (user interface), 2. n8n Manager AI Agent (orchestrator), 3. Reusable n8n Workflow Tools (deterministic operations), 4. GitHub (storage), 5. build.py (build step), 6. Website (read-only consumer), 7. FreeLLMAPI (LLM endpoint), Components (+14 more)

### Community 18 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.15
Nodes (13): 📝 Add a daily log, ☁️ Deployment, 🌟 Features, FitTrack 🏋️‍♂️📊, How it works, Key design decisions, 📐 Phase 2: Agent Architecture & Contract (Documented), 📂 Project structure (+5 more)

### Community 19 - "FitTrack Daily Log Schema"
Cohesion: 0.15
Nodes (13): Activities, Backward compatibility, File conventions, FitTrack Daily Log Schema, Generated output fields (for reference), Meal ID stability, Meals, Missing vs. explicitly empty arrays (+5 more)

### Community 20 - "2. add_meal"
Cohesion: 0.20
Nodes (10): 2. add_meal, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 21 - "4. delete_meal"
Cohesion: 0.20
Nodes (10): 4. delete_meal, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 22 - "5. undo_last_meal"
Cohesion: 0.20
Nodes (10): 5. undo_last_meal, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 23 - "6. log_water"
Cohesion: 0.20
Nodes (10): 6. log_water, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 24 - "8. add_workout"
Cohesion: 0.20
Nodes (10): 8. add_workout, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 25 - "9. get_summary"
Cohesion: 0.20
Nodes (10): 9. get_summary, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 26 - "11. get_calendar"
Cohesion: 0.22
Nodes (9): 11. get_calendar, Confirmation, Error Cases, GitHub Behavior, Idempotency, Input Schema, Output Schema, Purpose (+1 more)

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `FitTrack Agent Tool Specifications` connect `FitTrack Agent Tool Specifications` to `FitTrack Telegram Interaction Examples`, `2. add_meal`, `4. delete_meal`, `5. undo_last_meal`, `6. log_water`, `8. add_workout`, `9. get_summary`, `11. get_calendar`?**
  _High betweenness centrality (0.249) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `FitTrack Daily Log Schema` connect `FitTrack Daily Log Schema` to `test_build.py`, `FitTrack Telegram Interaction Examples`?**
  _High betweenness centrality (0.213) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._
- **Why does `parse()` connect `test_build.py` to `FitTrack Daily Log Schema`, `BuildTests`?**
  _High betweenness centrality (0.191) - this node is a cross-community bridge._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0971322849213691 - nodes in this community are weakly interconnected._
- **Should `FitTrack Agent Tool Specifications` be split into smaller, more focused modules?**
  _Cohesion score 0.046511627906976744 - nodes in this community are weakly interconnected._