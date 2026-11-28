# Graph Report - site-hfitness  (2026-11-28)

## Corpus Check
- 14 files · ~17,896 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .example 1, (none) 1, .css 1)

## Summary
- 187 nodes · 268 edges · 16 communities (13 shown, 3 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 3 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `8cb2dd94`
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
- 6. Source format: markdown vs JSON vs YAML
- BuildTests
- renderAll
- setGlobalTimeframe
- daysAgo

## God Nodes (most connected - your core abstractions)
1. `BuildTests` - 15 edges
2. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
3. `renderAll()` - 12 edges
4. `setText()` - 8 edges
5. `renderAdherenceChart()` - 8 edges
6. `renderMultiChart()` - 8 edges
7. `parse()` - 8 edges
8. `5. Interaction design` - 8 edges
9. `FitTrack 🏋️‍♂️📊` - 7 edges
10. `recentEntries()` - 7 edges

## Surprising Connections (you probably didn't know these)
- `☁️ Deployment` --references--> `main()`  [INFERRED]
  README.md → build.py

## Import Cycles
- None detected.

## Communities (16 total, 3 thin omitted)

### Community 0 - "Telegram Daily Check-In Agent — Redesign Document"
Cohesion: 0.08
Nodes (25): 10. Failure modes, 11. Phased plan, 12. Non-goals, 13. Decisions needed, 1. Goal, 2.1 Done in Phase 0, 2. Current architecture (as-is), 3. Target architecture (to-be) (+17 more)

### Community 1 - "2026-11-27.yaml"
Cohesion: 0.08
Nodes (25): activities, achieved, metric, target, body_fat, calories, calories_target, carbs (+17 more)

### Community 2 - "scripts.js"
Cohesion: 0.14
Nodes (11): activeData, activeGraphData, adherencePointCache, adherenceVisibility, chartPointCache, esc(), masterGraphHistory, positive() (+3 more)

### Community 5 - "UI Review — FitTrack Dashboard"
Cohesion: 0.33
Nodes (5): P0 — correctness (fix first), P1 — chart and layout, P2 — metrics to add, Suggested order, UI Review — FitTrack Dashboard

### Community 6 - "renderAdherenceChart"
Cohesion: 0.25
Nodes (11): cssVar(), drawXLabels(), emptyChart(), initTheme(), prepCanvas(), renderAdherenceChart(), renderMultiChart(), toggleAdherence() (+3 more)

### Community 7 - "build.py"
Cohesion: 0.17
Nodes (10): as_list(), compute_profile(), int_or_zero(), load_profile(), main(), meal_items(), meal_time(), number() (+2 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "meals"
Cohesion: 0.29
Nodes (7): meals, calories, category, items, portion, protein, time

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.18
Nodes (9): 📝 Add a daily log, ☁️ Deployment, 🌟 Features, FitTrack 🏋️‍♂️📊, 📂 Project structure, 🚀 Run locally, Telegram bot (via n8n), 🤖 Telegram check-in (planned) (+1 more)

### Community 11 - "6. Source format: markdown vs JSON vs YAML"
Cohesion: 0.33
Nodes (6): 6. Source format: markdown vs JSON vs YAML, Folder layout, Migration, Options, Recommendation, Why the calculus changed

### Community 13 - "renderAll"
Cohesion: 0.40
Nodes (10): avg(), latestValue(), recentEntries(), renderAll(), renderBody(), renderCalories(), renderMacros(), renderSteps() (+2 more)

### Community 14 - "setGlobalTimeframe"
Cohesion: 0.40
Nodes (6): applyCustomRange(), emptyView(), loadData(), localDate(), setGlobalTimeframe(), summarize()

### Community 15 - "daysAgo"
Cohesion: 0.60
Nodes (5): daysAgo(), logStreak(), renderAdherence(), stepStreak(), waterStreak()

## Knowledge Gaps
- **3 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Telegram Daily Check-In Agent — Redesign Document` connect `Telegram Daily Check-In Agent — Redesign Document` to `FitTrack 🏋️‍♂️📊`, `6. Source format: markdown vs JSON vs YAML`?**
  _High betweenness centrality (0.113) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.08 - nodes in this community are weakly interconnected._
- **Why does `main()` connect `build.py` to `FitTrack 🏋️‍♂️📊`?**
  _High betweenness centrality (0.099) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.14285714285714285 - nodes in this community are weakly interconnected._
- **Should `deploy.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._