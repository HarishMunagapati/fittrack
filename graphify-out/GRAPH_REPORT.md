# Graph Report - site-hfitness  (2026-11-30)

## Corpus Check
- 20 files · ~27,503 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 4 file(s) not represented in the graph (top: (none) 2, .example 1, .css 1)

## Summary
- 296 nodes · 428 edges · 15 communities (11 shown, 4 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 5 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `ca8c831f`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Telegram Daily Check-In Agent — Redesign Document
- 2026-11-27.yaml
- scripts.js
- AGENTS.md
- UI Review — FitTrack Dashboard
- WorkflowTests
- build.py
- deploy.yml
- test_build.py
- FitTrack 🏋️‍♂️📊
- 2026-11-29.yaml
- BuildTests
- AtomicBuildTests
- 2026-11-28.yaml

## God Nodes (most connected - your core abstractions)
1. `BuildTests` - 29 edges
2. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
3. `write_outputs()` - 12 edges
4. `renderAll()` - 12 edges
5. `AtomicBuildTests` - 11 edges
6. `WorkflowTests` - 8 edges
7. `renderAdherenceChart()` - 8 edges
8. `renderMultiChart()` - 8 edges
9. `setText()` - 8 edges
10. `parse()` - 8 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `write_outputs()`  [EXTRACTED]
  build.py → build.py  _Bridges community 13 → community 7_
- `write_outputs()` --calls--> `json`  [EXTRACTED]
  build.py →   _Bridges community 13 → community 9_

## Import Cycles
- None detected.

## Communities (15 total, 4 thin omitted)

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

### Community 7 - "build.py"
Cohesion: 0.24
Nodes (8): compute_profile(), load_profile(), main(), meal_items(), meal_time(), number(), parse(), sum_workout_calories()

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "test_build.py"
Cohesion: 0.12
Nodes (6): class_of(), detailed(), edge_label(), main(), DiagramTests, _write()

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.11
Nodes (16): Concurrency, Detailed graph, FitTrack n8n workflow, High level, Legend, Pending-meal state machine, Write guarantees, 📝 Add a daily log (+8 more)

### Community 11 - "2026-11-29.yaml"
Cohesion: 0.07
Nodes (26): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+18 more)

### Community 13 - "AtomicBuildTests"
Cohesion: 0.24
Nodes (3): write_outputs(), AtomicBuildTests, fail_second_replace()

### Community 14 - "2026-11-28.yaml"
Cohesion: 0.10
Nodes (20): activities, body_fat, calories, calories_target, carbs, date, fat, meals (+12 more)

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `BuildTests` connect `BuildTests` to `test_build.py`?**
  _High betweenness centrality (0.038) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `Telegram Daily Check-In Agent — Redesign Document` connect `Telegram Daily Check-In Agent — Redesign Document` to `FitTrack 🏋️‍♂️📊`?**
  _High betweenness centrality (0.022) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._
- **Why does `write_outputs()` connect `AtomicBuildTests` to `test_build.py`, `build.py`?**
  _High betweenness centrality (0.019) - this node is a cross-community bridge._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0971322849213691 - nodes in this community are weakly interconnected._
- **Should `deploy.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._