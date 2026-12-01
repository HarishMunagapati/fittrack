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
| `weight` | number (kg) | No | `0` | `0` = not logged. Fractions allowed. Boolean rejected. |
| `body_fat` | number (%) | No | `0` | Fractions allowed. Boolean rejected. |
| `waist` | number (cm) | No | `0` | Fractions allowed. Boolean rejected. |
| `sleep_hours` | number (hours) | No | `0` | Fractions allowed. Boolean rejected. |
| `resting_hr` | integer (bpm) | No | `0` | Fractions and booleans rejected. |
| `water` | number (litres) | No | `0` | Fractions allowed. Boolean rejected. |
| `water_target` | number (litres) | No | `0` | Explicit `0` or omitted = use profile computed target. Fractions allowed; negative and boolean rejected. |
| `calories` | integer (kcal) | No | `0` | Fallback when `meals` is empty/absent. Fractions and booleans rejected. |
| `calories_target` | integer (kcal) | No | `0` | Explicit `0` or omitted = use profile computed TDEE. Fractions and booleans rejected; negative rejected. |
| `protein` | integer (g) | No | `0` | Fallback when `meals` is empty/absent. Fractions and booleans rejected. |
| `protein_target` | integer (g) | No | `0` | Explicit `0` or omitted = use profile computed target. Fractions and booleans rejected; negative rejected. |
| `carbs` | integer (g) | No | `0` | Fractions and booleans rejected. |
| `carbs_target` | integer (g) | No | `0` | Explicit `0` or omitted = use profile computed target. Fractions and booleans rejected; negative rejected. |
| `fat` | integer (g) | No | `0` | Fractions and booleans rejected. |
| `fat_target` | integer (g) | No | `0` | Explicit `0` or omitted = use profile computed target. Fractions and booleans rejected; negative rejected. |
| `steps` | integer | No | `0` | Fractions and booleans rejected. |
| `steps_goal` | integer | No | `0` | Fractions and booleans rejected. Must be ≥ 1 if supplied. `0` = not configured (the template sets 10000 explicitly). |
| `meals` | array | No | `[]` | See Meals section. |
| `activities` | array | No | generated | See Activities section. |
| `workouts` | array | No | `[]` | See Workouts section. |
| `notes` | string | No | `""` | Free text, preserved verbatim. |
| `water_logs` | array | No | `[]` | Legacy; accepted but ignored. |

**Validation behavior for top-level numeric fields:**
- **Boolean values**: Rejected with error "`{field} must be a number, not boolean`". Field receives default value.
- **Fractional values for integer fields** (`calories`, `protein`, `carbs`, `fat`, `steps`, `steps_goal`, `resting_hr`, `calories_target`, `protein_target`, `carbs_target`, `fat_target`): Rejected with error "`{field} must be an integer`". Field receives default value.
- **Fractional values for float fields** (`weight`, `body_fat`, `waist`, `sleep_hours`, `water`, `water_target`): Accepted.
- **Negative values**: Rejected with error "`{field} must be >= {minimum}`". Field receives default value. Not clamped silently.
- **Missing keys**: Receive default value (no error).
- **Explicit zero targets**: `calories_target`, `protein_target`, `carbs_target`, `fat_target`, `water_target` accept `0` as the documented profile-derived fallback. Omitted and explicit-zero targets behave identically. Positive values are preserved.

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
- **New meals**: assigned a stable ULID-based ID (`meal_<ULID>`) by deterministic workflow logic, not by the LLM. Historical logs are not migrated.

## Activities

If `activities` is omitted, `null`, or empty, builder generates a single Steps row from `steps` and `steps_goal`.

When supplied, `activities` must be a list. Each item must be a mapping.

Activity object:

| Field | Type | Required |
|-------|------|----------|
| `metric` | string/scalar | Yes (non-empty) |
| `achieved` | string/scalar | Yes (non-empty) |
| `target` | string/scalar | No (default `""`) |
| `details` | string/scalar | No (default `""`) |

Scalar values (string, integer, float) are stringified in output. Booleans, lists and mappings are rejected with a validation error. Unknown extra keys are ignored.

Validation errors use the form `{date} activity {n}: {reason}`.

## Workouts

When supplied, `workouts` must be a list. Each item must be a mapping.

Workout object:

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `exercise` | string | Yes | Must be a non-empty string. |
| `duration` | string/integer | No | Must be a string or non-negative integer. Fractions and booleans rejected. |
| `intensity` | string | No | Must be a string when supplied. Booleans rejected. |
| `calories` | integer/string | No | Must be a non-negative integer or a digit-only string. Booleans, fractions, negative values and non-numeric strings rejected. Omitted output remains `""`. |

Valid string calories are normalized to integers in output. `calories` is summed into `workoutCalories` and subtracted from food calories for `netCalories`.

Validation errors use the form `{date} workout {n}: {reason}`.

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
| Top-level boolean value | Error |
| Top-level fractional value for integer field | Error |
| Top-level negative value | Error (field receives default) |
| Explicit zero target | Valid (profile fallback) |
| `activities` not a list | Error |
| Activity not a mapping | Error |
| Activity missing `metric`/`achieved` or non-scalar field | Error |
| `workouts` not a list | Error |
| Workout not a mapping | Error |
| Workout missing/empty `exercise` | Error |
| Workout duration not string/non-negative integer | Error |
| Workout calories negative, boolean, fractional, or non-numeric string | Error |

Errors are collected per file; `build.py` exits non-zero without writing outputs if any file has errors. Malformed activity/workout structures produce validation errors rather than Python exceptions.

## Backward compatibility

- Historical logs without `id` continue to work; no `id` key emitted.
- Scalar nutrition/portion fields continue to work.
- Omitted arrays default to legacy behaviour.
- Top-level `calories`/`protein` used only when `meals` is absent/empty.

## Future enhancements (not currently implemented)

- **Idempotency keys** for mutating tools to prevent duplicate records on retry.
- **Confirmation lifecycle** with pending operation storage and re-validation before write.
- **Legacy meal editing** by position or category+time match when `id` is absent.
- **Authoritative reporting** reading YAML directly from GitHub rather than relying on `data.json` freshness.
- **Meal category normalization** (e.g., `Snack` vs `Snacks`) — currently both accepted as-is.