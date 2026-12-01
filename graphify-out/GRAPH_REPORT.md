# Graph Report - site-hfitness  (2026-12-01)

## Corpus Check
- 47 files · ~65,363 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .css 1)

## Summary
- 801 nodes · 1011 edges · 44 communities (39 shown, 5 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 7 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `3f7e8a8a`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Telegram Daily Check-In Agent — Redesign Document
- 2026-11-27.yaml
- scripts.js
- AGENTS.md
- UI Review — FitTrack Dashboard
- Results
- build.py
- deploy.yml
- test_build.py
- FitTrack Telegram Interaction Examples
- 2026-11-29.yaml
- BuildTests
- AtomicBuildTests
- 2026-11-28.yaml
- phase3b_harness.mjs
- sample-daily-log.yaml
- FitTrack AI Agent Architecture
- workflow_harness.mjs
- FitTrack Daily Log Schema
- 2. add_meal
- 4. delete_meal
- 5. undo_last_meal
- 6. log_water
- 8. add_workout
- 9. get_summary
- 11. get_calendar
- n8n Workflow Migration Plan
- FitTrack Telegram Interaction Examples
- 3. edit_meal
- 7. update_metrics
- FitTrack Agent Tool Specifications
- 10. get_history
- Idempotency Design
- Phase 3B Test Report
- FT - get calendar
- FT - get daily_log
- FT - get history
- FT - get summary
- FT - GitHub Write
- FT - GitHub Read
- WorkflowTests
- run

## God Nodes (most connected - your core abstractions)
1. `BuildTests` - 62 edges
2. `FitTrack Agent Tool Specifications` - 20 edges
3. `FitTrack Telegram Interaction Examples` - 20 edges
4. `FitTrack AI Agent Architecture` - 17 edges
5. `n8n Workflow Migration Plan` - 16 edges
6. `parse()` - 15 edges
7. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
8. `write_outputs()` - 12 edges
9. `renderAll()` - 12 edges
10. `FitTrack Daily Log Schema` - 12 edges

## Surprising Connections (you probably didn't know these)
- `GitHub Behavior` --references--> `apply_profile_targets()`  [INFERRED]
  docs/agent-tools.md → build.py
- `Input` --references--> `parse()`  [INFERRED]
  docs/workflow-yaml-parse-serialize.md → build.py
- `Output Schema` --references--> `parse()`  [EXTRACTED]
  docs/agent-tools.md → build.py
- `Errors` --references--> `parse()`  [EXTRACTED]
  docs/workflow-yaml-parse-serialize.md → build.py
- `FitTrack Daily Log Schema` --references--> `parse()`  [EXTRACTED]
  SCHEMA.md → build.py

## Import Cycles
- None detected.

## Communities (44 total, 5 thin omitted)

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

### Community 6 - "Results"
Cohesion: 0.13
Nodes (14): 1. YAML parser, validator and serializer — 46/46, 2. PyYAML compatibility and round-trip — 5/5 files, 3. Read and write logic (Node harness) — 48/48, 4. Workflow export/import — 3/3, 5. Real n8n execution — happy path, 6. Real n8n execution — failure paths, 7. Repository test suite, Artifacts (+6 more)

### Community 7 - "build.py"
Cohesion: 0.08
Nodes (28): compute_profile(), load_profile(), main(), meal_items(), meal_time(), number(), parse(), parse_activities() (+20 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "test_build.py"
Cohesion: 0.06
Nodes (10): class_of(), detailed(), edge_label(), main(), DiagramTests, _write(), load(), Phase3BExportTests (+2 more)

### Community 10 - "FitTrack Telegram Interaction Examples"
Cohesion: 0.04
Nodes (38): Concurrency, Detailed graph, FitTrack n8n workflow, High level, Legend, Pending-meal state machine, Write guarantees, 📝 Add a daily log (+30 more)

### Community 11 - "2026-11-29.yaml"
Cohesion: 0.07
Nodes (26): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+18 more)

### Community 13 - "AtomicBuildTests"
Cohesion: 0.29
Nodes (3): write_outputs(), AtomicBuildTests, fail_second_replace()

### Community 14 - "2026-11-28.yaml"
Cohesion: 0.10
Nodes (20): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+12 more)

### Community 15 - "phase3b_harness.mjs"
Cohesion: 0.06
Nodes (33): cal, calAgg, calEmpty, calEntry, calPrep, calSel, calSelItems, daily (+25 more)

### Community 16 - "sample-daily-log.yaml"
Cohesion: 0.05
Nodes (39): activities, achieved, details, metric, target, body_fat, calories, calories_target (+31 more)

### Community 17 - "FitTrack AI Agent Architecture"
Cohesion: 0.08
Nodes (25): 1. Telegram (user interface), 2. n8n Manager AI Agent (orchestrator), 3. Reusable n8n Workflow Tools (deterministic operations), 4. GitHub (storage), 5. build.py (build step), 6. Website (read-only consumer), 7. FreeLLMAPI (LLM endpoint), Components (+17 more)

### Community 18 - "workflow_harness.mjs"
Cohesion: 0.07
Nodes (20): base64, context, createContext, failures, fileContext, listContext, logText, okBody (+12 more)

### Community 19 - "FitTrack Daily Log Schema"
Cohesion: 0.14
Nodes (14): Activities, Backward compatibility, File conventions, FitTrack Daily Log Schema, Future enhancements (not currently implemented), Generated output fields (for reference), Meal ID stability, Meals (+6 more)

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
Cohesion: 0.18
Nodes (11): 9. get_summary, Confirmation, Error Cases, Example, Field Semantics, GitHub Behavior, Idempotency, Input Schema (+3 more)

### Community 26 - "11. get_calendar"
Cohesion: 0.20
Nodes (10): 11. get_calendar, Confirmation, Error Cases, GitHub Behavior, Idempotency, Input Schema, Notes & Limitations, Output Schema (+2 more)

### Community 27 - "n8n Workflow Migration Plan"
Cohesion: 0.09
Nodes (22): Existing Nodes That Can Be Reused, Existing Workflow Responsibilities, Functionality to Preserve (Do Not Break), How the Manager Agent Will Call These Tools, Manual n8n Configuration (Phase 3A), Manual n8n Configuration (Phase 3B), Migration Sequence (Minimal Disruption), n8n Workflow Migration Plan (+14 more)

### Community 28 - "FitTrack Telegram Interaction Examples"
Cohesion: 0.10
Nodes (20): 10. Ambiguous Request → Clarification, 11. Destructive Action Requiring Confirmation, 12. Duplicate Message / Retry Handling, 13. Photo Meal (Future Vision), 14. Custom Date Range Summary, 15. Edit Legacy Meal (No ID), 16. Undo a Specific Meal (Safe Undo), 17. Concurrent Modification Detection (+12 more)

### Community 29 - "3. edit_meal"
Cohesion: 0.20
Nodes (10): 3. edit_meal, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 30 - "7. update_metrics"
Cohesion: 0.20
Nodes (10): 7. update_metrics, Confirmation, Error Cases, Example, GitHub Behavior, Idempotency, Input Schema, Output Schema (+2 more)

### Community 31 - "FitTrack Agent Tool Specifications"
Cohesion: 0.20
Nodes (10): Common Conventions, Confirmation Lifecycle (Design for Phase 3), FitTrack Agent Tool Specifications, Legacy Meal Handling, Meal Behaviour Rules (Tool Implementation Notes), Open Questions, Optimistic Concurrency, Reporting Strategy (+2 more)

### Community 32 - "10. get_history"
Cohesion: 0.20
Nodes (10): 10. get_history, Confirmation, Error Cases, GitHub Behavior, Idempotency, Input Schema, Notes & Limitations, Output Schema (+2 more)

### Community 33 - "Idempotency Design"
Cohesion: 0.40
Nodes (5): Idempotency Design, Idempotency vs confirmation, Scope and key derivation, SQLite table, State machine

### Community 34 - "Phase 3B Test Report"
Cohesion: 0.18
Nodes (10): 1. Code-node harness — 57/57, 2. Workflow export/import — 4/4, 3. Repository test suite — 84/84, Artifacts, Environment, Known limitations, Phase 3B Test Report, Reproduction (+2 more)

### Community 35 - "FT - get calendar"
Cohesion: 0.22
Nodes (9): Behaviour, Dependencies, Error Codes, FT - get calendar, Input Contract, Manual n8n Import Configuration, Notes & Limitations, Output Contract (failure) (+1 more)

### Community 36 - "FT - get daily_log"
Cohesion: 0.22
Nodes (9): Calling Expectations, Dependencies, Error Codes, FT - get daily_log, Implementation Details, Input Contract, Manual n8n Import Configuration, Output Contract (failure) (+1 more)

### Community 37 - "FT - get history"
Cohesion: 0.22
Nodes (9): Behaviour, Dependencies, Error Codes, FT - get history, Input Contract, Manual n8n Import Configuration, Notes & Limitations, Output Contract (failure) (+1 more)

### Community 38 - "FT - get summary"
Cohesion: 0.22
Nodes (9): Calculation / Target Resolution, Dependencies, Error Codes, Field Semantics, FT - get summary, Input Contract, Manual n8n Import Configuration, Output Contract (failure) (+1 more)

### Community 39 - "FT - GitHub Write"
Cohesion: 0.22
Nodes (8): Calling expectations, Credential, Errors, FT - GitHub Write, Input, Nodes, Output, Why HTTP Request instead of the GitHub node

### Community 40 - "FT - GitHub Read"
Cohesion: 0.25
Nodes (7): Calling expectations, Credential, Errors, FT - GitHub Read, Input, Nodes, Output

### Community 42 - "run"
Cohesion: 0.29
Nodes (7): readContext(), readResponse(), run(), writeContext(), writeResponse(), yamlParse(), yamlSerialize()

## Knowledge Gaps
- **5 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `parse()` connect `build.py` to `FitTrack Daily Log Schema`, `BuildTests`?**
  _High betweenness centrality (0.194) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `FitTrack Agent Tool Specifications` connect `FitTrack Agent Tool Specifications` to `10. get_history`, `Idempotency Design`, `build.py`, `FitTrack Telegram Interaction Examples`, `2. add_meal`, `4. delete_meal`, `5. undo_last_meal`, `6. log_water`, `8. add_workout`, `9. get_summary`, `11. get_calendar`, `3. edit_meal`, `7. update_metrics`?**
  _High betweenness centrality (0.193) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._
- **Why does `FitTrack Daily Log Schema` connect `FitTrack Daily Log Schema` to `FitTrack Telegram Interaction Examples`, `build.py`?**
  _High betweenness centrality (0.104) - this node is a cross-community bridge._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0971322849213691 - nodes in this community are weakly interconnected._
- **Should `Results` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._