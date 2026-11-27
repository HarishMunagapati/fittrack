# UI Review — FitTrack Dashboard

Reviewed `index.html`, `scripts.js`, `styles.css`, `logs.html` against the current `data.json`.
Ranked by user-visible impact.

**Status (2026-11-27):** every P0, P1, and P2 item below is implemented.
P0 1–9 and P1 1–11 are fixed; the P2 metrics now ship as cards, chart series, and log tables.
This file is kept as the review record.

---

## P0 — correctness (fix first)

| # | Issue | Where | Fix |
|---|-------|-------|-----|
| 1 | Week / Month / All Time cards show the **latest day's** numbers, only the label changes | `scripts.js:58-92` — `activeData` is only set for `today` | Aggregate the range: average calories/protein/water/steps, latest weight; or relabel the card to "Latest" |
| 2 | Custom date range redraws the chart but leaves the cards and label stale | `scripts.js:94-101` | Set `activeData` + label from the filtered range, then call the same render functions |
| 3 | Carbs and fat are hardcoded (`180g`, `55g`) and shown as if real | `scripts.js:50-51`, `index.html:85-98` | Add `carbs`/`fat` to YAML, or remove both cards until tracked |
| 4 | Logs page can crash or print `undefined` for partial entries | `logs.html:46,72,73` — `log.steps.toLocaleString()` on a missing field | Use `(log.steps ?? 0).toLocaleString()`, same for calories/water |
| 5 | "Today" is computed in UTC, so it is wrong from 00:00–05:30 IST | `scripts.js:24,67` — `toISOString()` | Format a local `YYYY-MM-DD` instead |
| 6 | Missing weight/calories/protein are plotted as `0`, so lines dive to the floor | `scripts.js:181-222` — every entry is drawn | Skip `<= 0` values and break the line segment |
| 7 | Invalid CSS unit kills the workout list spacing | `styles.css:437` — `gap: 0.75k` | `0.75rem` |
| 8 | Tooltip can render above the chart | `scripts.js:242` — `top: y - 100` | Clamp to `[0, chartHeight]` |
| 9 | Empty or missing `data.json` throws on load | `scripts.js:70` — `masterGraphHistory[0]` after a failed fetch | Return early with an empty state |

---

## P1 — chart and layout

1. **The left axis mixes units.** `scripts.js:169` prints `74kg | 150g` on one tick — two unrelated scales in one label. Keep weight on the left, calories on the right, and move protein/water to a normalized "0–100% of target" axis, or use small multiples.
2. **Water and steps are tracked but not charted.** Add water (0–4 L) and steps (% of goal) as toggleable series.
3. **X-axis labels overlap** past ~10 entries (`scripts.js:224-227`). Draw every Nth label, and include the year at boundaries.
4. **No empty state per range.** Cards keep the last entry when the selected range has no data.
5. **Cards lack context.** Add `% of target` and a 7-day average next to each achieved value.
6. **Toolbar CSS is duplicated** — `.toolbar-card`, `.toolbar-group`, and `.time-tab` are defined two or three times (`styles.css:200-356`). Merge into one block.
7. **Header claim is false.** `index.html:18` says "Dynamic Height-Based Targets" but targets are fixed `2200 / 140 / 3 / 10000`.
8. **Accessibility gaps:** canvas has no `aria-label` or fallback table; toggle checkboxes are `display:none` (`styles.css:374`) so keyboard focus is invisible; progress bars have no `role="progressbar"`; `* { transition }` ignores `prefers-reduced-motion`.
9. **Logs page has no filter or search.** Add a month filter and a text search; long histories become one huge page.
10. **Log badges show achieved only.** Add `/ target` so the card header answers "did I hit it?" without scrolling.
11. **No "last updated" indicator.** A static site with a build step benefits from showing the newest log date in the footer.

---

## P2 — metrics to add

Data first, then the card. Each needs a YAML field and a build/UI change.

| Metric | YAML field | Why |
|---|---|---|
| Carbs, fat | `carbs`, `carbs_target`, `fat`, `fat_target` | Makes the existing macro cards real |
| Profile | `profile.yaml` with `height`, `age`, `sex`, `activity_level` | Enables real TDEE, protein target, water target, and the Devine ideal-weight range the header already promises |
| Body fat / waist | `body_fat`, `waist` | Better trend than weight alone |
| Sleep / resting HR | `sleep_hours`, `resting_hr` | Recovery context for calorie and workout data |
| Net calories | derived: intake − workout burn | More honest than raw intake |
| 7-day weight trend | derived | Weekly change is the signal; daily weight is noise |
| Adherence % | derived: calories/protein/water/steps vs target | One number per metric, easy to scan |
| Streaks | derived | Logging streak, step-goal streak, water-goal streak |
| Weekly summary | derived | "This week: 6/7 logged, avg 1,940 kcal, −0.3 kg" |

---

## Suggested order

1. P0 items 1–8 (bugs, ~one small pass each).
2. P1 items 1–3 (chart clarity).
3. Add `carbs`/`fat` to YAML + cards.
4. Add `profile.yaml` and computed targets.
5. P1 items 9–11 (logs filters, badges, footer).
6. Derived metrics (adherence, trends, streaks).

Note: with one log the chart is a single dot. Seed a few days of history (or wait for the bot) before judging the chart layout.
