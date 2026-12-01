#!/usr/bin/env python3
"""Build data.json and profile.json from per-day YAML logs (logs/YYYY-MM-DD.yaml)."""
import glob
import json
import os
import re
import shutil
import stat
import sys
import tempfile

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
    # Reject booleans for all numeric fields (consistent with meal nutrition validation)
    if isinstance(value, bool):
        errors.append(f"{name} must be a number, not boolean")
        return default
    try:
        n = kind(value)
    except (TypeError, ValueError):
        errors.append(f"{name} must be a number")
        return default
    # For integer fields, reject fractional values (consistent with meal nutrition validation)
    if kind is int and not isinstance(value, str) and value != n:
        errors.append(f"{name} must be an integer")
        return default
    if n < minimum:
        errors.append(f"{name} must be >= {minimum}")
        return default
    return n


def meal_time(value):
    """Normalize a meal time to 'HH:MM'. YAML reads '12:00' as sexagesimal int 720."""
    if value is None or value == "" or isinstance(value, bool):
        return ""
    if isinstance(value, int):
        return f"{value // 60:02d}:{value % 60:02d}"
    return str(value)


def meal_items(meal, errors):
    fields = {}
    for key in ("items", "portion", "calories", "protein"):
        if key not in meal:
            fields[key] = []
            continue
        value = meal[key]
        if isinstance(value, list):
            fields[key] = value
        elif isinstance(value, (str, int, float, bool)):
            fields[key] = [value]
        else:
            errors.append(f"{key} must be a list or scalar")
            fields[key] = []

    foods = fields["items"]
    for key in ("portion", "calories", "protein"):
        if key in meal and len(fields[key]) != len(foods):
            errors.append(f"mismatched {key} length")
    for key in ("calories", "protein"):
        values = []
        for i, value in enumerate(fields[key]):
            try:
                if isinstance(value, bool) or value is None:
                    raise ValueError
                n = int(value)
                if not isinstance(value, str) and value != n:
                    raise ValueError
                if n < 0:
                    raise ValueError
                values.append(n)
            except (TypeError, ValueError, OverflowError):
                errors.append(f"{key}[{i}] must be a non-negative integer")
                values.append(0)
        fields[key] = values

    def nutrition(key, i):
        return fields[key][i] if i < len(fields[key]) else 0

    return [
        {
            "food": str(food),
            "portion": str(fields["portion"][i]) if i < len(fields["portion"]) else "",
            "calories": nutrition("calories", i),
            "protein": nutrition("protein", i),
        }
        for i, food in enumerate(foods)
    ]


def safe_int(value):
    """Best-effort integer for generated display values; validation reports the error later."""
    try:
        if isinstance(value, bool):
            return 0
        return int(value)
    except (TypeError, ValueError, OverflowError):
        return 0


def parse_activities(raw, steps, steps_goal, errors, date):
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        errors.append(f"{date}: activities must be a list")
        raw = []
    if raw:
        activities = []
        for index, activity in enumerate(raw, 1):
            label = f"{date} activity {index}"
            if not isinstance(activity, dict):
                errors.append(f"{label}: activity must be a mapping")
                continue
            item = {}
            for key in ("metric", "achieved", "target", "details"):
                value = activity.get(key, "")
                if value is None:
                    value = ""
                if isinstance(value, bool) or not isinstance(value, (str, int, float)):
                    errors.append(f"{label}: {key} must be a string")
                    value = ""
                if key in ("metric", "achieved") and not str(value).strip():
                    errors.append(f"{label}: {key} is required")
                item[key] = str(value)
            activities.append(item)
        if activities:
            return activities
    return [{"metric": "Steps", "achieved": f"{steps:,}", "target": f"{steps_goal:,}", "details": ""}]


def parse_workouts(raw, errors, date):
    if raw is None:
        raw = []
    if not isinstance(raw, list):
        errors.append(f"{date}: workouts must be a list")
        raw = []
    workouts = []
    for index, workout in enumerate(raw, 1):
        label = f"{date} workout {index}"
        if not isinstance(workout, dict):
            errors.append(f"{label}: workout must be a mapping")
            continue

        exercise = workout.get("exercise")
        if not isinstance(exercise, str) or not exercise.strip():
            errors.append(f"{label}: exercise must be a non-empty string")
            exercise = str(exercise) if exercise is not None else ""

        duration = workout.get("duration", "")
        if duration is None:
            duration = ""
        elif isinstance(duration, bool) or not isinstance(duration, (str, int, float)):
            errors.append(f"{label}: duration must be a string or integer")
            duration = ""
        elif isinstance(duration, float) and not duration.is_integer():
            errors.append(f"{label}: duration must be an integer, not a fraction")
            duration = ""
        elif isinstance(duration, (int, float)) and duration < 0:
            errors.append(f"{label}: duration must be >= 0")
            duration = ""
        elif isinstance(duration, float):
            duration = int(duration)

        intensity = workout.get("intensity", "")
        if intensity is None:
            intensity = ""
        if isinstance(intensity, bool) or not isinstance(intensity, str):
            errors.append(f"{label}: intensity must be a string")
            intensity = ""

        calories = workout.get("calories", "")
        if calories is None or calories == "":
            calories = ""
        elif isinstance(calories, bool):
            errors.append(f"{label}: calories must be a non-negative integer")
            calories = ""
        else:
            try:
                n = int(calories)
                if isinstance(calories, float) and not calories.is_integer():
                    raise ValueError
                if isinstance(calories, str) and not calories.strip().isdigit():
                    raise ValueError
                if n < 0:
                    raise ValueError
                calories = n
            except (TypeError, ValueError, OverflowError):
                errors.append(f"{label}: calories must be a non-negative integer")
                calories = ""

        workouts.append({
            "exercise": exercise,
            "duration": duration,
            "intensity": intensity,
            "calories": calories,
        })
    return workouts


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
    meal_ids = set()
    # Missing nutrition defaults to zero; explicit empty arrays must match food items.
    meals_raw = doc.get("meals", [])
    if not isinstance(meals_raw, list):
        errors.append(f"{date}: meals must be a list")
        meals_raw = []

    for index, meal in enumerate(meals_raw or [], 1):
        label = f"{date} meal {index}"
        if not isinstance(meal, dict):
            errors.append(f"{label}: meal must be a mapping")
            continue
        if not isinstance(meal.get("category"), str) or not meal["category"].strip():
            errors.append(f"{label}: each meal needs a category")
            continue
        label += f" ({meal['category']})"

        m_id = meal.get("id")
        if "id" in meal:
            if not isinstance(m_id, str) or not m_id.strip():
                errors.append(f"{label}: id must be a non-empty string")
                m_id = None
            else:
                m_id = m_id.strip()
                if m_id in meal_ids:
                    errors.append(f"{label}: duplicate meal id: {m_id}")
                meal_ids.add(m_id)

        meal_errors = []
        items = meal_items(meal, meal_errors)
        errors.extend(f"{label}: {error}" for error in meal_errors)
        # Handle pipe-delimited images for multiple photos per meal.
        rawImage = meal.get("image") or ""
        images = [i.strip() for i in str(rawImage).split('|') if i.strip()]
        m_data = {
            "category": str(meal["category"]),
            "time": meal_time(meal.get("time")),
            "image": images[0] if images else "",
            "images": images,  # All images for display thumbnails.
            "items": items,
            "calories": sum(i["calories"] for i in items),
            "protein": sum(i["protein"] for i in items),
        }
        if m_id:
            m_data["id"] = m_id
        meals.append(m_data)

    # When meals exist, their item sums are the truth. Top-level totals are only a
    # fallback for days logged without a meals list, so appended meals never go stale.
    calories = sum(m["calories"] for m in meals) if meals else doc.get("calories")
    protein = sum(m["protein"] for m in meals) if meals else doc.get("protein")

    activities = parse_activities(
        doc.get("activities"),
        safe_int(doc.get("steps")),
        safe_int(doc.get("steps_goal")),
        errors,
        date,
    )
    workouts = parse_workouts(doc.get("workouts"), errors, date)

    entry = {
        "date": date,
        "weight": number(doc.get("weight"), "weight", float, 0, errors),
        "calories": number(calories, "calories", int, 0, errors),
        # Zero is the documented "use profile-derived target" sentinel, so targets allow 0.
        "caloriesTarget": number(doc.get("calories_target"), "calories_target", int, 0, errors, 0),
        "protein": number(protein, "protein", int, 0, errors),
        "proteinTarget": number(doc.get("protein_target"), "protein_target", int, 0, errors, 0),
        "carbs": number(doc.get("carbs"), "carbs", int, 0, errors),
        "carbsTarget": number(doc.get("carbs_target"), "carbs_target", int, 0, errors, 0),
        "fat": number(doc.get("fat"), "fat", int, 0, errors),
        "fatTarget": number(doc.get("fat_target"), "fat_target", int, 0, errors, 0),
        "water": number(doc.get("water"), "water", float, 0, errors),
        "waterTarget": number(doc.get("water_target"), "water_target", float, 0, errors, 0),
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


def apply_profile_targets(entries, profile):
    """Fill zero/omitted targets from the profile; explicit positive values win."""
    for e in entries:
        e["caloriesTarget"] = e["caloriesTarget"] or profile.get("tdee") or 0
        e["proteinTarget"] = e["proteinTarget"] or profile.get("protein_target") or 0
        e["carbsTarget"] = e["carbsTarget"] or profile.get("carbs_target", 0)
        e["fatTarget"] = e["fatTarget"] or profile.get("fat_target", 0)
        e["waterTarget"] = e["waterTarget"] or profile.get("water_target") or 0
        e["stepsGoal"] = e["stepsGoal"] or 0


def write_outputs(entries, profile):
    outputs = [("data.json", entries), ("profile.json", profile)]
    temps = {}
    try:
        for path, value in outputs:
            fd, temp = tempfile.mkstemp(prefix=f".{path}.", suffix=".tmp", dir=".")
            temps[path] = temp
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(value, f, indent=2)
                f.write("\n")

        # Keep recoverable backups until both replacements have succeeded.
        backup_dir = tempfile.mkdtemp(prefix=".build-backup-", dir=".")
        keep_backup = False
        try:
            for path, _ in outputs:
                if os.path.exists(path):
                    mode = stat.S_IMODE(os.stat(path).st_mode)
                    shutil.copy2(path, os.path.join(backup_dir, path))
                    os.chmod(temps[path], mode)
            replaced = []
            try:
                for path, _ in outputs:
                    os.replace(temps[path], path)
                    replaced.append(path)
            except Exception:
                try:
                    for path in reversed(replaced):
                        backup = os.path.join(backup_dir, path)
                        if os.path.exists(backup):
                            os.replace(backup, path)
                        else:
                            os.unlink(path)
                except Exception:
                    keep_backup = True
                    raise
                raise
        finally:
            if not keep_backup:
                shutil.rmtree(backup_dir, ignore_errors=True)
    finally:
        for temp in temps.values():
            try:
                os.unlink(temp)
            except FileNotFoundError:
                pass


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

    apply_profile_targets(entries, profile)

    write_outputs(entries, profile)

    print(f"Built data.json from {len(entries)} log(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
