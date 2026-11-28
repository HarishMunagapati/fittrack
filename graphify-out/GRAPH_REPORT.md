# Graph Report - site-hfitness  (2026-11-28)

## Corpus Check
- 16 files · ~20,721 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 3 file(s) not represented in the graph (top: .example 1, (none) 1, .css 1)

## Summary
- 212 nodes · 303 edges · 14 communities (10 shown, 4 thin omitted)
- Extraction: 99% EXTRACTED · 1% INFERRED · 0% AMBIGUOUS · INFERRED: 2 edges (avg confidence: 0.85)
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `749c1dbb`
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
- 5. Interaction design
- BuildTests
- meals

## God Nodes (most connected - your core abstractions)
1. `BuildTests` - 15 edges
2. `Telegram Daily Check-In Agent — Redesign Document` - 14 edges
3. `renderAll()` - 12 edges
4. `renderAdherenceChart()` - 8 edges
5. `renderMultiChart()` - 8 edges
6. `setText()` - 8 edges
7. `parse()` - 8 edges
8. `5. Interaction design` - 8 edges
9. `WorkflowTests` - 7 edges
10. `FitTrack 🏋️‍♂️📊` - 7 edges

## Surprising Connections (you probably didn't know these)
- `main()` --calls--> `json`  [EXTRACTED]
  build.py →   _Bridges community 7 → community 9_

## Import Cycles
- None detected.

## Communities (14 total, 4 thin omitted)

### Community 0 - "Telegram Daily Check-In Agent — Redesign Document"
Cohesion: 0.09
Nodes (23): 10. Failure modes, 11. Phased plan, 12. Non-goals, 13. Decisions needed, 1. Goal, 2.1 Done in Phase 0, 2. Current architecture (as-is), 3. Target architecture (to-be) (+15 more)

### Community 1 - "2026-11-27.yaml"
Cohesion: 0.08
Nodes (25): activities, achieved, metric, target, body_fat, calories, calories_target, carbs (+17 more)

### Community 2 - "scripts.js"
Cohesion: 0.10
Nodes (43): activeData, activeGraphData, adherencePointCache, adherenceVisibility, applyCustomRange(), avg(), chartPointCache, cssVar() (+35 more)

### Community 5 - "UI Review — FitTrack Dashboard"
Cohesion: 0.33
Nodes (5): P0 — correctness (fix first), P1 — chart and layout, P2 — metrics to add, Suggested order, UI Review — FitTrack Dashboard

### Community 7 - "build.py"
Cohesion: 0.17
Nodes (10): as_list(), compute_profile(), int_or_zero(), load_profile(), main(), meal_items(), meal_time(), number() (+2 more)

### Community 8 - "deploy.yml"
Cohesion: 0.13
Nodes (14): runs-on, steps, jobs, build, name, on, push, branches (+6 more)

### Community 9 - "test_build.py"
Cohesion: 0.17
Nodes (6): class_of(), detailed(), edge_label(), main(), DiagramTests, _write()

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.11
Nodes (16): Concurrency, Detailed graph, FitTrack n8n workflow, High level, Legend, Pending-meal state machine, Write guarantees, 📝 Add a daily log (+8 more)

### Community 11 - "5. Interaction design"
Cohesion: 0.25
Nodes (8): 5.1 Proactive prompts (via n8n), 5.2 Wizard steps, 5.3 Commands, 5.4 Rules, 5.5 Meal photo intake (Phase 2, via n8n), 5.6 Missed prompts / silent days, 5.7 Custom menu (optional), 5. Interaction design

### Community 13 - "meals"
Cohesion: 0.29
Nodes (7): meals, calories, category, items, portion, protein, time

## Knowledge Gaps
- **4 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Telegram Daily Check-In Agent — Redesign Document` connect `Telegram Daily Check-In Agent — Redesign Document` to `FitTrack 🏋️‍♂️📊`, `5. Interaction design`?**
  _High betweenness centrality (0.043) - this node is a cross-community bridge._
- **Should `Telegram Daily Check-In Agent — Redesign Document` be split into smaller, more focused modules?**
  _Cohesion score 0.08695652173913043 - nodes in this community are weakly interconnected._
- **Why does `BuildTests` connect `BuildTests` to `test_build.py`?**
  _High betweenness centrality (0.021) - this node is a cross-community bridge._
- **Should `2026-11-27.yaml` be split into smaller, more focused modules?**
  _Cohesion score 0.07692307692307693 - nodes in this community are weakly interconnected._
- **Should `scripts.js` be split into smaller, more focused modules?**
  _Cohesion score 0.0971322849213691 - nodes in this community are weakly interconnected._
- **Should `deploy.yml` be split into smaller, more focused modules?**
  _Cohesion score 0.13333333333333333 - nodes in this community are weakly interconnected._
- **Should `FitTrack 🏋️‍♂️📊` be split into smaller, more focused modules?**
  _Cohesion score 0.10526315789473684 - nodes in this community are weakly interconnected._