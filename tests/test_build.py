import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build  # noqa: E402


def _write(tmp_path, name, content):
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return str(p)


def test_meal_calories_sum_when_day_total_missing(tmp_path):
    path = _write(tmp_path, "2026-11-27.yaml", "date: 2026-11-27\nmeals:\n  - category: Breakfast\n    items: [Rolled Oats, Honey]\n    calories: [300, 50]\n")
    entry, errors = build.parse(path)
    assert not errors
    assert entry["calories"] == 350


def test_meal_calories_scalar_is_supported(tmp_path):
    path = _write(tmp_path, "2026-11-27.yaml", "date: 2026-11-27\nmeals:\n  - category: Breakfast\n    items: [Rolled Oats]\n    calories: 450\n")
    entry, errors = build.parse(path)
    assert not errors
    assert entry["calories"] == 450


def test_protein_falls_back_to_meal_items(tmp_path):
    path = _write(tmp_path, "2026-11-28.yaml", "date: 2026-11-28\nmeals:\n  - category: Lunch\n    items: [Chicken, Rice]\n    calories: [400, 60]\n    protein: [40, 8]\n")
    entry, errors = build.parse(path)
    assert not errors
    assert entry["protein"] == 48


def test_bad_date_reports_error(tmp_path):
    path = _write(tmp_path, "2026-11-29.yaml", "date: 2026/11/29\n")
    entry, errors = build.parse(path)
    assert errors
    assert "date must be YYYY-MM-DD" in errors[0]


def test_workout_calories_sum(tmp_path):
    path = _write(tmp_path, "2026-11-30.yaml", "date: 2026-11-30\ncalories: 2000\nworkouts:\n  - exercise: Running\n    duration: 30\n    intensity: Moderate\n    calories: 350\n")
    entry, errors = build.parse(path)
    assert not errors
    assert entry["netCalories"] == 1650
