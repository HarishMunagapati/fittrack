# Graph Report - site-hfitness  (2026-11-28)

## Corpus Check
- 14 files · ~18,289 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .example 1, (none) 1, .css 1)

## Summary
- 192 nodes · 276 edges · 11 communities (7 shown, 4 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 3 edges (avg confidence: 0.88)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `290ec5f5`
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
- FitTrack 🏋️‍♂️📊
- BuildTests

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

## Communities (11 total, 4 thin omitted)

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
Cohesion: 0.13
Nodes (11): as_list(), compute_profile(), int_or_zero(), load_profile(), main(), meal_items(), meal_time(), number() (+3 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.18
Nodes (9): 📝 Add a daily log, ☁️ Deployment, 🌟 Features, FitTrack 🏋️‍♂️📊, 📂 Project structure, 🚀 Run locally, Telegram bot (via n8n), 🤖 Telegram check-in (planned) (+1 more)

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Telegram Daily Check-In Agent — Redesign Document` connect `Telegram Daily Check-In Agent — Redesign Document` to `FitTrack 🏋️‍♂️📊`?**
  _High betweenness centrality (0.115) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.06451612903225806 - nodes in this community are weakly interconnected._
- **Why does `main()` connect `build.py` to `FitTrack 🏋️‍♂️📊`?**
  _High betweenness centrality (0.105) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.06060606060606061 - nodes in this community are weakly interconnected._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0971322849213691 - nodes in this community are weakly interconnected._
- **Should `build.py` be split into smaller, more focused modules?**
  _Cohesion score 0.12923076923076923 - nodes in this community are weakly interconnected._
- **Should `deploy.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._