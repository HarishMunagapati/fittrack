# FitTrack Daily Log Schema

Authoritative validation is implemented in `build.py::parse()` and exercised by `tests/test_build.py`. This document describes the contract for human readers and tool authors.

## File conventions

- Location: `logs/YYYY-MM-DD.yaml`
- Filename **must** match the `date` field exactly (`YYYY-MM-DD`).
- One file per day; `build.py` processes all `logs/*.yaml`.

## Top-level fields

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `date` | string `YYYY-MM-DD` | Yes | — | Must match filename. |
| `weight` | number (kg) | No | `0` | `0` = not logged. |
| `body_fat` | number (%) | No | `0` | |
| `waist` | number (cm) | No | `0` | |
| `sleep_hours` | number (hours) | No | `0` | |
| `resting_hr` | integer (bpm) | No | `0` | |
| `water` | number (litres) | No | `0` | |
| `water_target` | number (litres) | No | `0` | `0` = use profile computed target. |
| `calories` | integer (kcal) | No | `0` | Fallback when `meals` is empty/absent. |
| `calories_target` | integer (kcal) | No | `0` | `0` = use profile computed TDEE. |
| `protein` | integer (g) | No | `0` | Fallback when `meals` is empty/absent. |
| `protein_target` | integer (g) | No | `0` | `0` = use profile computed target. |
| `carbs` | integer (g) | No | `0` | |
| `carbs_target` | integer (g) | No | `0` | `0` = use profile computed target. |
| `fat` | integer (g) | No | `0` | |
| `fat_target` | integer (g) | No | `0` | `0` = use profile computed target. |
| `steps` | integer | No | `0` | |
| `steps_goal` | integer | No | `10000` | |
| `meals` | array | No | `[]` | See Meals section. |
| `activities` | array | No | generated | See Activities section. |
| `workouts` | array | No | `[]` | See Workouts section. |
| `notes` | string | No | `""` | Free text, preserved verbatim. |
| `water_logs` | array | No | `[]` | Legacy; accepted but ignored. |

## Meals

`meals` is a list of meal objects. Each meal:

| Field | Type | Required | Default | Notes |
|-------|------|----------|---------|-------|
| `category` | string | **Yes** | — | e.g., Breakfast, Lunch, Dinner, Snack, Post-workout. |
| `time` | string `HH:MM` | No | `""` | Bare `12:30` in YAML is parsed as sexagesimal int 750; builder normalizes. |
| `id` | string | No | omitted | If present: must be non-empty, unique within the day. Leading/trailing whitespace trimmed. Omitting the key entirely leaves output unchanged (legacy compatible). |
| `items` | array of string / string | Yes | — | Food names. Scalar auto-wrapped to single-element array. |
| `portion` | array of string / string | No | `""` per item | Omitted → empty string per item. Present → must match `items` length. |
| `calories` | array of int / int | No | `0` per item | Omitted → `0` per item. Present → must match `items` length. Each entry must be a non-negative integer; booleans and fractions rejected. |
| `protein` | array of int / int | No | `0` per item | Same rules as `calories`. |
| `image` | string | No | `""` | Optional. Pipe-delimited (`path1.jpg\|path2.jpg`) for multiple photos. |

### Missing vs. explicitly empty arrays

- **Omitted key** (e.g., no `portion`): legacy defaults apply (empty string / zero per food item).
- **Present but empty array** (`portion: []`) when `items` has entries: **validation error** — lengths must match.
- **Both `items: []` and matching empty arrays**: valid, produces an empty meal (no food items).

### Scalar vs. array

All four food-item fields (`items`, `portion`, `calories`, `protein`) accept either a scalar or an array. Scalars are wrapped to a single-element array. This preserves backward compatibility with logs written before parallel-array support.

### Meal ID stability

- **Legacy meals without `id`**: builder omits `id` in output — no change to `data.json`.
- **New meals**: should be assigned a stable ID by deterministic workflow logic (e.g., `meal_YYYYMMDD_NNN`), not by the LLM.

## Activities

If `activities` is omitted or empty, builder generates a single Steps row from `steps` and `steps_goal`.

Activity object:

| Field | Type | Required |
|-------|------|----------|
| `metric` | string | Yes |
| `achieved` | string | Yes |
| `target` | string | No (default `""`) |
| `details` | string | No (default `""`) |

All values are stringified in output.

## Workouts

Workout object:

| Field | Type | Required |
|-------|------|----------|
| `exercise` | string | Yes |
| `duration` | string/integer | No |
| `intensity` | string | No |
| `calories` | integer/string | No |

`calories` is summed into `workoutCalories` and subtracted from food calories for `netCalories`.

## Profile

`profile.yaml` (not per-day) supplies:

| Field | Type | Required | Values |
|-------|------|----------|--------|
| `height_cm` | number | Yes | ≥ 50 |
| `age` | integer | Yes | ≥ 1 |
| `sex` | string | Yes | `male` \| `female` |
| `activity_level` | string | Yes | `sedentary`, `light`, `moderate`, `active`, `very_active` |

Builder computes TDEE, macro targets, water target, BMI, healthy range, ideal weight → `profile.json`.

## Generated output fields (for reference)

`data.json` entries add:

- `workoutCalories` (sum of workout calories)
- `netCalories` (food calories − workout calories)
- `caloriesTarget`, `proteinTarget`, `carbsTarget`, `fatTarget`, `waterTarget`, `stepsGoal` (filled from profile when day-level target is `0`)

Meal objects in output gain `image` (first photo), `images` (array), and meal totals `calories`/`protein` (sum of items).

## Validation summary

| Condition | Result |
|-----------|--------|
| `date` missing or malformed | Error |
| Filename ≠ `date.yaml` | Error |
| `meals` not a list | Error |
| Meal not a mapping | Error |
| Meal missing/empty `category` | Error |
| `id` present but not non-empty string | Error |
| Duplicate `id` within day | Error |
| Present nutrition array length ≠ `items` length | Error |
| Nutrition value not non-negative integer | Error |
| Boolean nutrition value | Error |
| Fractional nutrition value | Error |
| Top-level numeric fields negative | Clamped to minimum (0 or 1 for targets) |

Errors are collected per file; `build.py` exits non-zero without writing outputs if any file has errors.

## Backward compatibility

- Historical logs without `id` continue to work; no `id` key emitted.
- Scalar nutrition/portion fields continue to work.
- Omitted arrays default to legacy behaviour.
- Top-level `calories`/`protein` used only when `meals` is absent/empty.