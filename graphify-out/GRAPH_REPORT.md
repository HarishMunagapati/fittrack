# Graph Report - site-hfitness  (2026-11-27)

## Corpus Check
- 13 files · ~12,417 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .example 1, (none) 1, .css 1)

## Summary
- 170 nodes · 248 edges · 11 communities (9 shown, 2 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 3 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8c5f486b`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Telegram Daily Check-In Agent — Redesign Document
- 2026-11-27.yaml
- scripts.js
- AGENTS.md
- UI Review — FitTrack Dashboard
- renderAdherenceChart
- build.py
- deploy.yml
- meals
- FitTrack 🏋️‍♂️📊

## God Nodes (most connected - your core abstractions)
1. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
2. `renderAll()` - 12 edges
3. `parse()` - 12 edges
4. `setText()` - 8 edges
5. `renderAdherenceChart()` - 8 edges
6. `renderMultiChart()` - 8 edges
7. `FitTrack 🏋️‍♂️📊` - 7 edges
8. `5. Interaction design` - 7 edges
9. `daysAgo()` - 7 edges
10. `recentEntries()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `☁️ Deployment` --references--> `main()`  [INFERRED]
  README.md → build.py
- `test_bad_date_reports_error()` --calls--> `parse()`  [EXTRACTED]
  tests/test_build.py → build.py
- `test_meal_calories_scalar_is_supported()` --calls--> `parse()`  [EXTRACTED]
  tests/test_build.py → build.py
- `test_meal_calories_sum_when_day_total_missing()` --calls--> `parse()`  [EXTRACTED]
  tests/test_build.py → build.py
- `test_protein_falls_back_to_meal_items()` --calls--> `parse()`  [EXTRACTED]
  tests/test_build.py → build.py

## Import Cycles
- None detected.

## Communities (11 total, 2 thin omitted)

### Community 0 - "Telegram Daily Check-In Agent — Redesign Document"
Cohesion: 0.07
Nodes (30): 10. Failure modes, 11. Phased plan, 12. Non-goals, 13. Decisions needed, 1. Goal, 2.1 Done in Phase 0, 2. Current architecture (as-is), 3. Target architecture (to-be) (+22 more)

### Community 1 - "2026-11-27.yaml"
Cohesion: 0.08
Nodes (25): activities, achieved, metric, target, body_fat, calories, calories_target, carbs (+17 more)

### Community 2 - "scripts.js"
Cohesion: 0.12
Nodes (32): activeData, activeGraphData, adherencePointCache, adherenceVisibility, applyCustomRange(), avg(), chartPointCache, daysAgo() (+24 more)

### Community 5 - "UI Review — FitTrack Dashboard"
Cohesion: 0.33
Nodes (5): P0 — correctness (fix first), P1 — chart and layout, P2 — metrics to add, Suggested order, UI Review — FitTrack Dashboard

### Community 6 - "renderAdherenceChart"
Cohesion: 0.25
Nodes (11): cssVar(), drawXLabels(), emptyChart(), initTheme(), prepCanvas(), renderAdherenceChart(), renderMultiChart(), toggleAdherence() (+3 more)

### Community 7 - "build.py"
Cohesion: 0.16
Nodes (16): as_list(), compute_profile(), int_or_zero(), load_profile(), main(), meal_items(), number(), parse() (+8 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "meals"
Cohesion: 0.33
Nodes (6): meals, calories, category, items, portion, protein

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.18
Nodes (9): 📝 Add a daily log, ☁️ Deployment, 🌟 Features, FitTrack 🏋️‍♂️📊, 📂 Project structure, 🚀 Run locally, Telegram bot (via n8n), 🤖 Telegram check-in (planned) (+1 more)

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Telegram Daily Check-In Agent — Redesign Document` connect `Telegram Daily Check-In Agent — Redesign Document` to `FitTrack 🏋️‍♂️📊`?**
  _High betweenness centrality (0.101) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.06666666666666667 - nodes in this community are weakly interconnected._
- **Why does `☁️ Deployment` connect `FitTrack 🏋️‍♂️📊` to `build.py`?**
  _High betweenness centrality (0.073) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.12380952380952381 - nodes in this community are weakly interconnected._
- **Should `deploy.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._