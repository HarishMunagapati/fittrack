#!/usr/bin/env python3
"""Build data.json and profile.json from per-day YAML logs (logs/YYYY-MM-DD.yaml)."""
import glob
import json
import os
import re
import sys

import yaml

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
ACTIVITY = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
    "very_active": 1.9,
}


def number(value, name, kind, minimum, errors, default=0):
    if value is None:
        return default
    try:
        n = kind(value)
    except (TypeError, ValueError):
        errors.append(f"{name} must be a number")
        return default
    if n < minimum:
        errors.append(f"{name} must be >= {minimum}")
        return default
    return n


def int_or_zero(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def as_list(value):
    if isinstance(value, list):
        return value
    return [value] if value else []


def meal_time(value):
    """Normalize a meal time to 'HH:MM'. YAML reads '12:00' as sexagesimal int 720."""
    if value is None or value == "" or isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return f"{value // 60:02d}:{value % 60:02d}"
    return str(value)


def meal_items(meal):
    foods = meal.get("items") or []
    portions = as_list(meal.get("portion"))
    calories = as_list(meal.get("calories"))
    protein = as_list(meal.get("protein"))
    return [
        {
            "food": str(food),
            "portion": str(portions[i]) if i < len(portions) else "",
            "calories": int_or_zero(calories[i]) if i < len(calories) else 0,
            "protein": int_or_zero(protein[i]) if i < len(protein) else 0,
        }
        for i, food in enumerate(foods)
    ]


def sum_meals(meals):
    total = 0
    for meal in meals or []:
        for c in as_list(meal.get("calories")):
            try:
                total += int(c)
            except (TypeError, ValueError):
                pass
    return total


def sum_workout_calories(workouts):
    total = 0
    for w in workouts:
        try:
            total += int(w.get("calories") or 0)
        except (TypeError, ValueError):
            pass
    return total


def parse(path):
    errors = []
    with open(path, encoding="utf-8") as f:
        doc = yaml.safe_load(f)
    if not isinstance(doc, dict):
        return None, ["file must be a YAML mapping"]

    date = str(doc.get("date", ""))
    if not DATE_RE.match(date):
        errors.append("date must be YYYY-MM-DD")
    elif os.path.basename(path) != f"{date}.yaml":
        errors.append(f"filename must be {date}.yaml")

    meals = []
    for meal in doc.get("meals") or []:
        if not isinstance(meal, dict) or not meal.get("category"):
            errors.append("each meal needs a category")
            continue
        items = meal_items(meal)
        meals.append({
            "category": str(meal["category"]),
            "time": meal_time(meal.get("time")),
            "image": str(meal.get("image") or ""),
            "items": items,
            "calories": sum(i["calories"] for i in items),
            "protein": sum(i["protein"] for i in items),
        })

    # When meals exist, their item sums are the truth. Top-level totals are only a
    # fallback for days logged without a meals list, so appended meals never go stale.
    calories = doc.get("calories")
    if meals:
        calories = sum(m["calories"] for m in meals)
    elif calories is None:
        calories = sum_meals(doc.get("meals"))

    protein = doc.get("protein")
    if meals:
        protein = sum(m["protein"] for m in meals)
    elif protein is None:
        protein = sum(m["protein"] for m in meals)

    activities = doc.get("activities")
    if activities:
        activities = [
            {k: str(a.get(k, "")) for k in ("metric", "achieved", "target", "details")}
            for a in activities
        ]
    else:
        steps = int(doc.get("steps") or 0)
        goal = int(doc.get("steps_goal") or 0)
        activities = [{"metric": "Steps", "achieved": f"{steps:,}", "target": f"{goal:,}", "details": ""}]

    workouts = [
        {
            "exercise": str(w.get("exercise", "")),
            "duration": w.get("duration", ""),
            "intensity": str(w.get("intensity", "")),
            "calories": w.get("calories", ""),
        }
        for w in doc.get("workouts") or []
    ]

    entry = {
        "date": date,
        "weight": number(doc.get("weight"), "weight", float, 0, errors),
        "calories": number(calories, "calories", int, 0, errors),
        "caloriesTarget": number(doc.get("calories_target"), "calories_target", int, 1, errors, 0),
        "protein": number(protein, "protein", int, 0, errors),
        "proteinTarget": number(doc.get("protein_target"), "protein_target", int, 1, errors, 0),
        "carbs": number(doc.get("carbs"), "carbs", int, 0, errors),
        "carbsTarget": number(doc.get("carbs_target"), "carbs_target", int, 1, errors, 0),
        "fat": number(doc.get("fat"), "fat", int, 0, errors),
        "fatTarget": number(doc.get("fat_target"), "fat_target", int, 1, errors, 0),
        "water": number(doc.get("water"), "water", float, 0, errors),
        "waterTarget": number(doc.get("water_target"), "water_target", float, 0.1, errors, 0),
        "steps": number(doc.get("steps"), "steps", int, 0, errors),
        "stepsGoal": number(doc.get("steps_goal"), "steps_goal", int, 1, errors, 0),
        "bodyFat": number(doc.get("body_fat"), "body_fat", float, 0, errors),
        "waist": number(doc.get("waist"), "waist", float, 0, errors),
        "sleepHours": number(doc.get("sleep_hours"), "sleep_hours", float, 0, errors),
        "restingHr": number(doc.get("resting_hr"), "resting_hr", int, 0, errors),
        "activities": activities,
        "meals": meals,
        "workouts": workouts,
        "notes": str(doc.get("notes") or "").strip(),
    }
    entry["workoutCalories"] = sum_workout_calories(workouts)
    entry["netCalories"] = entry["calories"] - entry["workoutCalories"]
    return entry, errors


def load_profile():
    if not os.path.exists("profile.yaml"):
        return {}, []
    errors = []
    with open("profile.yaml", encoding="utf-8") as f:
        doc = yaml.safe_load(f) or {}
    if not isinstance(doc, dict):
        return {}, ["profile.yaml must be a mapping"]
    height = number(doc.get("height_cm"), "height_cm", float, 50, errors, 0)
    age = number(doc.get("age"), "age", int, 1, errors, 0)
    sex = str(doc.get("sex", "")).lower()
    if sex not in ("male", "female"):
        errors.append("sex must be male or female")
    activity = str(doc.get("activity_level", "")).lower()
    if activity not in ACTIVITY:
        errors.append(f"activity_level must be one of {', '.join(ACTIVITY)}")
    if errors:
        return {}, errors
    return {"height_cm": height, "age": age, "sex": sex, "activity_level": activity}, []


def compute_profile(p, weight):
    h = p["height_cm"]
    age = p["age"]
    sex = p["sex"]
    w = weight if weight > 0 else 70.0
    bmr = 10 * w + 6.25 * h - 5 * age + (5 if sex == "male" else -161)
    tdee = int(round(bmr * ACTIVITY[p["activity_level"]] / 10.0) * 10)
    protein = int(round(1.8 * w))
    fat = int(round(tdee * 0.25 / 9))
    carbs = int(round(max(0, tdee - protein * 4 - fat * 9) / 4))
    h_m = h / 100
    height_in = h / 2.54
    ideal = 50 + 2.3 * (height_in - 60) if sex == "male" else 45.5 + 2.3 * (height_in - 60)
    return {
        "height_cm": h,
        "age": age,
        "sex": sex,
        "activity_level": p["activity_level"],
        "tdee": tdee,
        "protein_target": protein,
        "water_target": round(0.035 * w, 1),
        "carbs_target": carbs,
        "fat_target": fat,
        "latest_weight": round(weight, 1),
        "bmi": round(w / (h_m * h_m), 1),
        "healthy_weight_min": round(18.5 * h_m * h_m, 1),
        "healthy_weight_max": round(24.9 * h_m * h_m, 1),
        "ideal_weight": round(ideal, 1),
    }


def main():
    paths = sorted(glob.glob("logs/*.yaml"))
    if not paths:
        print("No logs found in logs/*.yaml")
        return 1

    entries, report = [], []
    for path in paths:
        try:
            entry, errors = parse(path)
        except Exception as exc:
            report.append(f"[ERROR] {path}: {exc}")
            continue
        if errors:
            report.append(f"[!] {path}: {', '.join(errors)}")
        elif entry:
            entries.append(entry)

    profile, profile_errors = load_profile()
    report.extend(profile_errors)

    if report:
        print("--- VALIDATION ISSUES ---")
        for line in report:
            print(line)
        return 1

    entries.sort(key=lambda e: e["date"], reverse=True)

    if profile:
        latest_weight = next((e["weight"] for e in entries if e["weight"] > 0), 0)
        profile = compute_profile(profile, latest_weight)

    for e in entries:
        e["caloriesTarget"] = e["caloriesTarget"] or profile.get("tdee") or 0
        e["proteinTarget"] = e["proteinTarget"] or profile.get("protein_target") or 0
        e["carbsTarget"] = e["carbsTarget"] or profile.get("carbs_target", 0)
        e["fatTarget"] = e["fatTarget"] or profile.get("fat_target", 0)
        e["waterTarget"] = e["waterTarget"] or profile.get("water_target") or 0
        e["stepsGoal"] = e["stepsGoal"] or 0

    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
        f.write("\n")
    with open("profile.json", "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)
        f.write("\n")

    print(f"Built data.json from {len(entries)} log(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
