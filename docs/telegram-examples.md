# FitTrack Telegram Interaction Examples

Each example shows:
- **User** — what the user types/sends.
- **Agent interpretation** — how the manager agent parses intent.
- **Tool called** — which n8n workflow tool is invoked.
- **Tool result** — structured JSON returned by the tool.
- **Bot reply** — what the user sees.

---

## 1. Adding Breakfast

**User:**
```
Breakfast: Oats 1 cup 300cal 10g protein, Banana 1 medium 105cal 1g protein
```

**Agent interpretation:**
- Intent: `add_meal`
- Date: today
- Category: Breakfast (inferred from "Breakfast:" prefix)
- Time: now (not specified)
- Items: ["Oats", "Banana"]
- Portions: ["1 cup", "1 medium"]
- Calories: [300, 105]
- Protein: [10, 1]

**Tool called:** `add_meal`

**Tool input:**
```json
{
  "category": "Breakfast",
  "time": "08:15",
  "items": ["Oats", "Banana"],
  "portion": ["1 cup", "1 medium"],
  "calories": [300, 105],
  "protein": [10, 1],
  "idempotency_key": "123456789:50"
}
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1",
    "meal": {
      "id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1",
      "category": "Breakfast",
      "time": "08:15",
      "items": [
        { "food": "Oats", "portion": "1 cup", "calories": 300, "protein": 10 },
        { "food": "Banana", "portion": "1 medium", "calories": 105, "protein": 1 }
      ],
      "calories": 405,
      "protein": 11
    },
    "day_totals": { "calories": 2165, "protein": 138, "net_calories": 1815 }
  }
}
```

**Bot reply:**
```
✅ Logged Breakfast (08:15)
• Oats — 1 cup — 300 kcal, 10g protein
• Banana — 1 medium — 105 kcal, 1g protein
Total: 405 kcal, 11g protein

Day total: 2,165 kcal / 2,000 target | 138g / 140g protein
Net after workouts: 1,815 kcal
```

---

## 2. Adding a Meal with Incomplete Nutrition

**User:**
```
Lunch: Grilled chicken, rice, broccoli
```

**Agent interpretation:**
- Intent: `add_meal`
- Category: Lunch
- Items: ["Grilled chicken", "rice", "broccoli"]
- No portions, calories, or protein provided → will default to "" / 0.

**Tool called:** `add_meal`

**Tool input:**
```json
{
  "category": "Lunch",
  "items": ["Grilled chicken", "rice", "broccoli"],
  "idempotency_key": "123456789:51"
}
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W2",
    "meal": {
      "id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W2",
      "category": "Lunch",
      "time": "12:32",
      "items": [
        { "food": "Grilled chicken", "portion": "", "calories": 0, "protein": 0 },
        { "food": "rice", "portion": "", "calories": 0, "protein": 0 },
        { "food": "broccoli", "portion": "", "calories": 0, "protein": 0 }
      ],
      "calories": 0,
      "protein": 0
    },
    "day_totals": { "calories": 2165, "protein": 138, "net_calories": 1815 }
  }
}
```

**Bot reply:**
```
✅ Logged Lunch (12:32)
• Grilled chicken — not specified
• rice — not specified
• broccoli — not specified
Total: 0 kcal, 0g protein

💡 Add nutrition later with: "Edit lunch: chicken 250cal 40g, rice 200cal 4g, broccoli 50cal 3g"
```

---

## 3. Correcting a Meal (edit_meal)

**User:**
```
Edit breakfast: oats 310cal 11g protein
```

**Agent interpretation:**
- Intent: `edit_meal`
- Target: today's Breakfast meal (find by category+time or ask if ambiguous)
- Changes: calories[0]=310, protein[0]=11

**Agent clarification (if multiple breakfasts):**
> "You have 2 breakfasts today. Which one? 1) 08:15 Oats+Banana 2) 06:30 Coffee"

**User:** `1`

**Tool called:** `edit_meal`

**Tool input:**
```json
{
  "meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1",
  "calories": [310, 105],
  "protein": [11, 1],
  "idempotency_key": "123456789:52"
}
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1",
    "meal": {
      "id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1",
      "category": "Breakfast",
      "time": "08:15",
      "items": [
        { "food": "Oats", "portion": "1 cup", "calories": 310, "protein": 11 },
        { "food": "Banana", "portion": "1 medium", "calories": 105, "protein": 1 }
      ],
      "calories": 415,
      "protein": 12
    },
    "day_totals": { "calories": 2175, "protein": 139, "net_calories": 1825 },
    "diff": {
      "calories": { "before": [300, 105], "after": [310, 105] },
      "protein": { "before": [10, 1], "after": [11, 1] }
    }
  }
}
```

**Bot reply:**
```
✅ Updated Breakfast (08:15)
Oats: 300→310 kcal, 10→11g protein
New meal total: 415 kcal, 12g protein

Day total: 2,175 kcal | 139g protein
```

---

## 4. Deleting a Meal

**User:**
```
Delete my snack
```

**Agent interpretation:**
- Intent: `delete_meal`
- Target: today's Snack meal (category match)

**Agent confirmation:**
> "Delete Snack (16:00) — Greek Yogurt + Almonds, 260 kcal, 21g protein? Reply 'yes <operation_id>' to confirm."

**User:** `yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X1`

**Tool called:** `delete_meal`

**Tool input:**
```json
{ "meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W4", "idempotency_key": "123456789:53" }
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "deleted_meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W4",
    "day_totals": { "calories": 1500, "protein": 106, "net_calories": 1150 }
  }
}
```

**Bot reply:**
```
🗑️ Deleted Snack (16:00)
Day total: 1,500 kcal | 106g protein
Net after workouts: 1,150 kcal
```

---

## 5. Logging Water

**User:**
```
Water 500ml
```

**Agent interpretation:**
- Intent: `log_water`
- Amount: 0.5 litres

**Tool called:** `log_water`

**Tool input:**
```json
{ "amount": 0.5, "idempotency_key": "123456789:54" }
```

**Tool result:**
```json
{ "success": true, "data": { "water": 2.5, "water_target": 2.6 } }
```

**Bot reply:**
```
💧 Water: 2.5 / 2.6 L
```

---

## 6. Updating Weight and Steps

**User:**
```
Weight 73.5kg, steps 9200
```

**Agent interpretation:**
- Intent: `update_metrics`
- Fields: weight=73.5, steps=9200

**Tool called:** `update_metrics`

**Tool input:**
```json
{ "weight": 73.5, "steps": 9200, "idempotency_key": "123456789:55" }
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "updated": { "weight": 73.5, "steps": 9200 },
    "day_totals": { "calories": 1500, "protein": 106, "net_calories": 1150 }
  }
}
```

**Bot reply:**
```
⚖️ Weight: 73.5 kg
👟 Steps: 9,200 / 10,000
```

---

## 7. Adding a Workout

**User:**
```
Workout: Running 30 min moderate 350 cal
```

**Agent interpretation:**
- Intent: `add_workout`
- Exercise: Running
- Duration: "30"
- Intensity: "moderate"
- Calories: 350

**Tool called:** `add_workout`

**Tool input:**
```json
{ "exercise": "Running", "duration": "30", "intensity": "moderate", "calories": 350, "idempotency_key": "123456789:56" }
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "workout": { "exercise": "Running", "duration": "30", "intensity": "moderate", "calories": 350 },
    "day_totals": { "calories": 1500, "protein": 106, "workout_calories": 350, "net_calories": 1150 }
  }
}
```

**Bot reply:**
```
🏃 Logged Running — 30 min — Moderate — 350 kcal
Net calories: 1,150 kcal
```

---

## 8. Today's Summary

**User:**
```
/today
```
or
```
How am I doing today?
```

**Agent interpretation:**
- Intent: `get_summary`
- Period: today

**Tool called:** `get_summary`

**Tool input:**
```json
{ "period": "today" }
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "period": "today",
    "days": 1,
    "avg_calories": 1500,
    "avg_protein": 106,
    "avg_water": 2.5,
    "avg_steps": 9200,
    "weight_change": 0,
    "calorie_adherence": 75,
    "protein_adherence": 76,
    "water_adherence": 96,
    "steps_adherence": 92
  }
}
```

**Bot reply:**
```
📊 Today (2026-11-27)
🔥 Calories: 1,500 / 2,000 (75%)
🥩 Protein: 106 / 140g (76%)
💧 Water: 2.5 / 2.6 L (96%)
👟 Steps: 9,200 / 10,000 (92%)
⚖️ Weight: 73.5 kg
⚡ Net: 1,150 kcal (after 350 kcal workout)
```

---

## 9. Historical Query

**User:**
```
How was last week?
```

**Agent interpretation:**
- Intent: `get_summary`
- Period: week (last 7 days)

**Tool called:** `get_summary`

**Tool input:**
```json
{ "period": "week" }
```

**Tool result:**
```json
{
  "success": true,
  "data": {
    "period": "week",
    "days": 7,
    "avg_calories": 1820,
    "avg_protein": 128,
    "avg_water": 2.1,
    "avg_steps": 7800,
    "weight_change": -0.4,
    "calorie_adherence": 71,
    "protein_adherence": 85,
    "water_adherence": 62,
    "steps_adherence": 43
  }
}
```

**Bot reply:**
```
📈 Last 7 days (2026-11-21 → 2026-11-27)
Avg calories: 1,820 (71% target)
Avg protein: 128g (85%)
Avg water: 2.1 L (62%)
Avg steps: 7,800 (43%)
Weight change: -0.4 kg
```

---

## 10. Ambiguous Request → Clarification

**User:**
```
Log chicken
```

**Agent interpretation:**
- Ambiguous: could be `add_meal` (which meal?), `edit_meal` (which meal?), or incomplete `add_meal`.

**Bot reply:**
```
I'm not sure what you'd like to log. Could you clarify?

Examples:
• "Lunch: chicken breast 200g 250cal 40g protein"
• "Edit dinner: chicken 300cal"
• "Add workout: cycling 30min 300cal"
```

---

## 11. Destructive Action Requiring Confirmation

**User:**
```
Delete breakfast
```

**Agent interpretation:**
- Intent: `delete_meal`
- Target: today's Breakfast (but there are 2)

**Bot reply (clarification + confirmation):**
```
You have 2 breakfasts today:
1) 08:15 — Oats + Banana (415 kcal)
2) 06:30 — Coffee (5 kcal)

Which one? Reply with 1 or 2.
```

**User:** `1`

**Bot reply:**
```
Delete Breakfast (08:15) — Oats + Banana, 415 kcal, 12g protein?
Reply 'yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X1' to confirm.
```

**User:** `yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X1`

**Tool called:** `delete_meal` → result → bot confirms deletion.

---

## 12. Duplicate Message / Retry Handling

**Scenario:** Telegram redelivers the same update for "Breakfast: oats 300cal" (network retry).

**First delivery:** the workflow derives key `123456789:57`, the agent calls `add_meal`, and the meal is created as `meal_01J8Z9K2M3N4P5Q6R7S8T9V0W1`.

**Second delivery (same message):** the same key and the same payload hash are seen → the tool returns the stored result with the same meal ID. No duplicate meal is appended.

**Different message with identical text:** a new `message_id` produces a new key, so a second meal is created — correct, because the user sent a new request.

**Secondary safeguards:** the n8n `update_id` offset and `N8N_CONCURRENCY_PRODUCTION_LIMIT=1` reduce duplicates, but they are not idempotency and do not replace the mandatory key.

---

## 13. Photo Meal (Future Vision)

**User sends photo of breakfast.**

**Agent interpretation:**
- Photo received → trigger existing photo-upload workflow.
- LLM vision extracts: "Oats, berries, honey" + estimates portions.
- Agent proposes: "I see: Oats 1 cup, Mixed berries ½ cup, Honey 1 tbsp. Log as Breakfast 450 kcal, 11g protein? Reply 'yes' or correct."

**User:** `yes`

**Tool called:** `add_meal` with extracted items + uploaded photo paths.

---

## 14. Custom Date Range Summary

**User:**
```
Summary Nov 20 to Nov 26
```

**Agent interpretation:**
- Intent: `get_summary`
- Period: custom
- Start: 2026-11-20, End: 2026-11-26

**Tool called:** `get_summary`

**Tool input:**
```json
{ "period": "custom", "start_date": "2026-11-20", "end_date": "2026-11-26" }
```

---

## 15. Edit Legacy Meal (No ID)

**User:**
```
Edit yesterday's lunch: chicken 300cal 45g
```

**Agent interpretation:**
- Target: 2026-11-26, category Lunch.
- That meal has no `id` (legacy).

**Agent behavior (deterministic):**
> "That meal doesn't have an ID yet. I found one Lunch meal on 2026-11-26 at 12:30. Is that the one? Reply 'yes' to confirm, or I can assign it an ID first."

**User:** `yes`

**Agent calls:** `edit_meal` with `meal_id: "legacy:2"` and `idempotency_key: "123456789:58"` (tool verifies the index, assigns ID `meal_01J8Z9K2M3N4P5Q6R7S8T9V0W5` during mutation) → result → bot confirms edit.

**Note:** The tool assigns a stable ULID to the legacy meal during the first successful mutation, checks it against the latest YAML, and reuses it on retry. Subsequent edits use that ID.

---

## 16. Undo a Specific Meal (Safe Undo)

**User:**
```
/undo
```

**Agent interpretation:**
- Intent: `undo_last_meal`
- But the tool now requires explicit `meal_id` for safety.

**Agent behavior:**
> "Which meal would you like to undo? Here are today's meals:
> 1) Breakfast 08:15 — Oats + Banana (415 kcal)
> 2) Lunch 12:30 — Chicken + Rice (650 kcal)
> 3) Snack 16:00 — Yogurt + Almonds (260 kcal)
> Reply with the number, or 'cancel'."

**User:** `3`

**Bot reply:**
```
Undo Snack (16:00) — Yogurt + Almonds, 260 kcal, 21g protein?
Reply 'yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X3' to confirm.
```

**User:** `yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X3`

**Tool called:** `undo_last_meal` with `meal_id: "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W3"` and `idempotency_key: "123456789:59"`

**Tool result:**
```json
{
  "success": true,
  "data": {
    "deleted_meal_id": "meal_01J8Z9K2M3N4P5Q6R7S8T9V0W3",
    "deleted_meal_category": "Snack",
    "day_totals": { "calories": 1500, "protein": 106, "net_calories": 1150 }
  }
}
```

**Bot reply:**
```
↩️ Undid Snack (16:00)
Day total: 1,500 kcal | 106g protein
Net after workouts: 1,150 kcal
```

---

## 17. Concurrent Modification Detection

**Scenario:** User confirms an edit, but another process (or another user message) modified the log in the meantime.

**Agent confirmation:**
> "Edit Breakfast (08:15) — Oats: 300→310 kcal? Reply 'yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X1' to confirm."

**User:** `yes op_01J8Z9K2M3N4P5Q6R7S8T9V0X1`

**Tool behavior:** Re-reads GitHub file. If SHA changed since confirmation was stored:
```
{ "success": false, "error": "CONCURRENT_MODIFICATION", "message": "The log was modified since you confirmed. Please review and confirm again." }
```

**Bot reply:**
```
⚠️ The log was modified while you were confirming. Please check the current state and try again.
```

---

## Summary of Confirmation Requirements

| Tool | Confirmation | Idempotency key | Trigger |
|------|--------------|-----------------|---------|
| `add_meal` | No | **Yes** | — |
| `edit_meal` | **Yes** | **Yes** | Destructive modification |
| `delete_meal` | **Yes** | **Yes** | Deletion |
| `undo_last_meal` | **Yes** | **Yes** | Deletion |
| `log_water` | No | **Yes** | — |
| `update_metrics` | No | **Yes** | — |
| `add_workout` | No | **Yes** | — |
| `get_*` | No | No | Read-only |

---

## Error Message Patterns

| Tool error code | Bot reply template |
|-----------------|-------------------|
| `VALIDATION_ERROR` | "I couldn't log that: {message}. Please check {field}." |
| `NOT_FOUND` | "I couldn't find {meal/log} for {date}." |
| `DUPLICATE_ID` | "That meal ID already exists. Try again?" |
| `NO_CHANGES` | "Nothing to update. What would you like to change?" |
| `EMPTY_LOG` | "No meals to undo today." |
| `GITHUB_AMBIGUOUS` | "GitHub may not have saved that. I'm checking before retrying." |
| `IDEMPOTENCY_CONFLICT` | "That request was already used for a different change. Please send a new message." |
| `OPERATION_IN_PROGRESS` | "That request is still being processed. Please wait a moment." |
| `PARSE_ERROR` | "The log file has errors. Run `build.py` to see details." |
| `CONCURRENT_MODIFICATION` | "The log was modified since you confirmed. Please review and confirm again." |
| `CONFIRMATION_EXPIRED` | "Confirmation expired. Please re-request the action." |