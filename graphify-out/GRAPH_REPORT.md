# Graph Report - site-hfitness  (2026-11-27)

## Corpus Check
- 9 files · ~5,291 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 2 file(s) not represented in the graph (top: (none) 1, .css 1)

## Summary
- 63 nodes · 72 edges · 11 communities (9 shown, 2 thin omitted)
- Extraction: 100% EXTRACTED · 0% INFERRED · 0% AMBIGUOUS
- Token cost: 0 input · 0 output

## Graph Freshness
- Built from commit: `d0eed4ff`
- Run `git rev-parse HEAD` and compare to check if the graph is stale.
- Run `graphify update .` after code changes (no API cost).

## Community Hubs (Navigation)
- Daily Fitness Log — 2026-11-27
- Daily Fitness Log — {{DATE}}
- scripts.js
- AGENTS.md
- renderMultiChart
- setDashboardTimeframe
- renderMultiChart
- update_data.py
- deploy.yml
- steps
- FitTrack 🏋️‍♂️📊

## God Nodes (most connected - your core abstractions)
1. `Daily Fitness Log — {{DATE}}` - 6 edges
2. `setGlobalTimeframe()` - 6 edges
3. `renderMultiChart()` - 6 edges
4. `Daily Fitness Log — 2026-11-27` - 6 edges
5. `generate()` - 5 edges
6. `FitTrack 🏋️‍♂️📊` - 5 edges
7. `steps` - 5 edges
8. `parse_markdown()` - 3 edges
9. `toggleTheme()` - 3 edges
10. `updateThemeButton()` - 3 edges

## Surprising Connections (you probably didn't know these)
- `toggleTheme()` --calls--> `renderMultiChart()`  [EXTRACTED]
  scripts.js → scripts.js  _Bridges community 4 → community 6_
- `setGlobalTimeframe()` --calls--> `renderMultiChart()`  [EXTRACTED]
  scripts.js → scripts.js  _Bridges community 5 → community 6_

## Import Cycles
- None detected.

## Communities (11 total, 2 thin omitted)

### Community 0 - "Daily Fitness Log — 2026-11-27"
Cohesion: 0.29
Nodes (6): 🥗 Calories & Meals (Itemized Breakdown), Daily Fitness Log — 2026-11-27, 📝 Notes & Reflections, 📷 Progress & Food Photos, 🏃 Steps & Activity, 🏋️ Workouts

### Community 1 - "Daily Fitness Log — {{DATE}}"
Cohesion: 0.29
Nodes (6): 🥗 Calories & Meals (Itemized Breakdown), Daily Fitness Log — {{DATE}}, 📝 Notes & Reflections, 📷 Progress & Food Photos, 🏃 Steps & Activity, 🏋️ Workouts

### Community 2 - "scripts.js"
Cohesion: 0.29
Nodes (5): activeGraphData, chartPointCache, masterGraphHistory, seriesVisibility, timeframesData

### Community 4 - "renderMultiChart"
Cohesion: 0.67
Nodes (3): initTheme(), toggleTheme(), updateThemeButton()

### Community 5 - "setDashboardTimeframe"
Cohesion: 0.40
Nodes (5): renderCalories(), renderMacros(), renderSteps(), renderWorkouts(), setGlobalTimeframe()

### Community 6 - "renderMultiChart"
Cohesion: 0.50
Nodes (4): applyCustomRange(), loadMarkdownData(), renderMultiChart(), toggleSeries()

### Community 8 - "deploy.yml"
Cohesion: 0.25
Nodes (7): runs-on, jobs, build, name, on, push, branches

### Community 9 - "steps"
Cohesion: 0.33
Nodes (6): steps, name, run, uses, with, python-version

### Community 10 - "FitTrack 🏋️‍♂️📊"
Cohesion: 0.25
Nodes (7): 1. Prerequisites, 2. Run Locally, FitTrack 🏋️‍♂️📊, 🚀 Getting Started & Local Development, 📝 How to Add & Update Daily Logs, 🌟 Key Features, 📂 Project Structure

## Knowledge Gaps
- **2 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `steps` connect `steps` to `deploy.yml`?**
  _High betweenness centrality (0.026) - this node is a cross-community bridge._
- **Why does `build` connect `deploy.yml` to `steps`?**
  _High betweenness centrality (0.025) - this node is a cross-community bridge._