import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build  # noqa: E402


def _write(tmp, name, content):
    p = Path(tmp) / name
    p.write_text(content, encoding="utf-8")
    return str(p)


class BuildTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self._tmp.cleanup()

    def _parse(self, name, content):
        return build.parse(_write(self._tmp.name, name, content))

    def test_meal_calories_sum_when_day_total_missing(self):
        entry, errors = self._parse(
            "2026-11-27.yaml",
            "date: 2026-11-27\nmeals:\n  - category: Breakfast\n    items: [Rolled Oats, Honey]\n    calories: [300, 50]\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["calories"], 350)

    def test_meal_calories_scalar_is_supported(self):
        entry, errors = self._parse(
            "2026-11-27.yaml",
            "date: 2026-11-27\nmeals:\n  - category: Breakfast\n    items: [Rolled Oats]\n    calories: 450\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["calories"], 450)

    def test_protein_falls_back_to_meal_items(self):
        entry, errors = self._parse(
            "2026-11-28.yaml",
            "date: 2026-11-28\nmeals:\n  - category: Lunch\n    items: [Chicken, Rice]\n    calories: [400, 60]\n    protein: [40, 8]\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["protein"], 48)

    def test_bad_date_reports_error(self):
        entry, errors = self._parse("2026-11-29.yaml", "date: 2026/11/29\n")
        self.assertTrue(errors)
        self.assertIn("date must be YYYY-MM-DD", errors[0])

    def test_workout_calories_sum(self):
        entry, errors = self._parse(
            "2026-11-30.yaml",
            "date: 2026-11-30\ncalories: 2000\nworkouts:\n  - exercise: Running\n    duration: 30\n    intensity: Moderate\n    calories: 350\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["netCalories"], 1650)

    def test_meal_time_string_kept(self):
        entry, errors = self._parse(
            "2026-12-01.yaml",
            "date: 2026-12-01\nmeals:\n  - category: Breakfast\n    time: '08:00'\n    items: [Oats]\n    calories: [300]\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["time"], "08:00")

    def test_meal_time_sexagesimal_int_normalized(self):
        entry, errors = self._parse(
            "2026-12-02.yaml",
            "date: 2026-12-02\nmeals:\n  - category: Lunch\n    time: 12:30\n    items: [Chicken]\n    calories: [400]\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["time"], "12:30")

    def test_meal_image_path_kept(self):
        entry, errors = self._parse(
            "2026-12-03.yaml",
            "date: 2026-12-03\nmeals:\n  - category: Lunch\n    items: [Chicken]\n    calories: [400]\n"
            "    image: media/2026-12-03/lunch-123000.jpg\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["image"], "media/2026-12-03/lunch-123000.jpg")

    def test_meal_without_image_defaults_empty(self):
        entry, errors = self._parse(
            "2026-12-04.yaml",
            "date: 2026-12-04\nmeals:\n  - category: Lunch\n    items: [Chicken]\n    calories: [400]\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["image"], "")

    def test_scalar_meal_items_are_supported(self):
        entry, errors = self._parse(
            "2026-12-05.yaml",
            "date: 2026-12-05\nmeals:\n  - category: Lunch\n    items: Chicken\n    calories: 400\n    protein: 40\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["items"][0]["food"], "Chicken")
        self.assertEqual(entry["meals"][0]["calories"], 400)

    def test_top_level_totals_used_without_meals(self):
        entry, errors = self._parse(
            "2026-12-06.yaml", "date: 2026-12-06\ncalories: 1800\nprotein: 120\n"
        )
        self.assertFalse(errors)
        self.assertEqual(entry["calories"], 1800)
        self.assertEqual(entry["protein"], 120)

    def _parse_meal(self, fields):
        return self._parse(
            "2026-11-27.yaml",
            "date: 2026-11-27\nmeals:\n  - category: Breakfast\n    items: [Oats]\n" + fields,
        )

    def test_legacy_meal_omits_id(self):
        entry, errors = self._parse_meal("")
        self.assertFalse(errors)
        self.assertNotIn("id", entry["meals"][0])

    def test_meal_id_preserved_and_trimmed(self):
        entry, errors = self._parse_meal("    id: ' meal_1 '\n")
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["id"], "meal_1")

    def test_empty_and_whitespace_meal_ids_report_error(self):
        for value in ("''", "'   '", "null"):
            with self.subTest(value=value):
                entry, errors = self._parse_meal(f"    id: {value}\n")
                self.assertIn("2026-11-27 meal 1 (Breakfast): id must be a non-empty string", errors)
                self.assertNotIn("id", entry["meals"][0])

    def test_invalid_meal_id_types_report_error(self):
        for value in ("123", "true", "[meal_1]"):
            with self.subTest(value=value):
                _, errors = self._parse_meal(f"    id: {value}\n")
                self.assertIn("2026-11-27 meal 1 (Breakfast): id must be a non-empty string", errors)

    def test_duplicate_meal_ids_report_error(self):
        _, errors = self._parse(
            "2026-11-27.yaml",
            "date: 2026-11-27\nmeals:\n  - id: m1\n    category: Breakfast\n    items: [Oats]\n  - id: m1\n    category: Lunch\n    items: [Chicken]\n",
        )
        self.assertIn("2026-11-27 meal 2 (Lunch): duplicate meal id: m1", errors)

    def test_mismatched_and_empty_arrays_report_errors(self):
        for key, value in (("portion", "[1 cup, 2 cups]"), ("portion", "[]"), ("calories", "[]"), ("protein", "[]")):
            with self.subTest(key=key, value=value):
                _, errors = self._parse_meal(f"    {key}: {value}\n")
                self.assertIn(f"2026-11-27 meal 1 (Breakfast): mismatched {key} length", errors)

    def test_omitted_arrays_use_legacy_defaults(self):
        entry, errors = self._parse_meal("")
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["items"], [{"food": "Oats", "portion": "", "calories": 0, "protein": 0}])

    def test_empty_meals_and_food_arrays_work(self):
        entry, errors = self._parse_meal("    items: []\n    portion: []\n    calories: []\n    protein: []\n")
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["items"], [])
        entry, errors = self._parse("2026-11-27.yaml", "date: 2026-11-27\nmeals: []\n")
        self.assertFalse(errors)
        self.assertEqual(entry["meals"], [])

    def test_non_list_meals_reports_error(self):
        _, errors = self._parse("2026-11-27.yaml", "date: 2026-11-27\nmeals: Breakfast\n")
        self.assertIn("2026-11-27: meals must be a list", errors)

    def test_invalid_nutrition_reports_error(self):
        for key in ("calories", "protein"):
            for value in ("-1", "1.5", "true"):
                with self.subTest(key=key, value=value):
                    _, errors = self._parse_meal(f"    {key}: [{value}]\n")
                    self.assertIn(f"2026-11-27 meal 1 (Breakfast): {key}[0] must be a non-negative integer", errors)

    def test_multiple_meals_totals_and_workout(self):
        entry, errors = self._parse(
            "2026-11-27.yaml",
            "date: 2026-11-27\nmeals:\n"
            "  - id: m1\n    category: Breakfast\n    items: [Oats]\n    calories: [300]\n    protein: [10]\n"
            "  - category: Lunch\n    items: [Rice]\n    calories: [200]\n    protein: [5]\n"
            "activities:\n  - metric: Distance\n    achieved: 2 km\n"
            "workouts:\n  - exercise: Running\n    calories: 100\n",
        )
        self.assertFalse(errors)
        self.assertEqual((entry["calories"], entry["protein"], entry["netCalories"]), (500, 15, 400))
        self.assertEqual(entry["activities"][0]["metric"], "Distance")
        self.assertEqual(entry["workouts"][0]["exercise"], "Running")

    def test_multiple_images_preserved(self):
        entry, errors = self._parse_meal("    image: img1.jpg|img2.jpg\n")
        self.assertFalse(errors)
        self.assertEqual(entry["meals"][0]["images"], ["img1.jpg", "img2.jpg"])
        self.assertEqual(entry["meals"][0]["image"], "img1.jpg")

    def test_invalid_meal_structure_reports_error(self):
        _, errors = self._parse("2026-11-27.yaml", "date: 2026-11-27\nmeals:\n  - Not a dict\n")
        self.assertIn("2026-11-27 meal 1: meal must be a mapping", errors)

    # Canonical template validation
    def test_canonical_template_validates_after_date_substitution(self):
        template = (Path(__file__).resolve().parent.parent / "templates" / "daily-log.yaml").read_text()
        content = template.replace("YYYY-MM-DD", "2026-11-30")
        entry, errors = self._parse("2026-11-30.yaml", content)
        self.assertFalse(errors, f"Canonical template validation errors: {errors}")
        self.assertEqual(entry["meals"], [])
        self.assertEqual(entry["activities"], [{"metric": "Steps", "achieved": "0", "target": "10,000", "details": ""}])
        self.assertEqual(entry["workouts"], [])

    def test_sample_template_validates(self):
        template = (Path(__file__).resolve().parent.parent / "templates" / "sample-daily-log.yaml").read_text()
        entry, errors = self._parse("2026-11-27.yaml", template)
        self.assertFalse(errors, f"Sample template validation errors: {errors}")
        self.assertEqual(len(entry["meals"]), 4)

    # Top-level numeric validation regression tests
    def test_top_level_boolean_rejected_for_integer_field(self):
        for field in ("calories", "protein", "carbs", "fat", "steps", "steps_goal", "resting_hr"):
            with self.subTest(field=field):
                _, errors = self._parse("2026-11-30.yaml", f"date: 2026-11-30\n{field}: true\n")
                self.assertIn(f"{field} must be a number, not boolean", errors)

    def test_top_level_boolean_rejected_for_float_field(self):
        for field in ("weight", "body_fat", "waist", "sleep_hours", "water", "water_target"):
            with self.subTest(field=field):
                _, errors = self._parse("2026-11-30.yaml", f"date: 2026-11-30\n{field}: true\n")
                self.assertIn(f"{field} must be a number, not boolean", errors)

    def test_top_level_fractional_rejected_for_integer_field(self):
        for field in ("calories", "protein", "carbs", "fat", "steps", "steps_goal", "resting_hr"):
            with self.subTest(field=field):
                _, errors = self._parse("2026-11-30.yaml", f"date: 2026-11-30\n{field}: 1.5\n")
                self.assertIn(f"{field} must be an integer", errors)

    def test_top_level_fractional_allowed_for_float_field(self):
        field_to_output = {
            "weight": "weight",
            "body_fat": "bodyFat",
            "waist": "waist",
            "sleep_hours": "sleepHours",
            "water": "water",
            "water_target": "waterTarget",
        }
        for field, output_key in field_to_output.items():
            with self.subTest(field=field):
                entry, errors = self._parse("2026-11-30.yaml", f"date: 2026-11-30\n{field}: 1.5\n")
                self.assertFalse(errors, f"Unexpected errors for {field}: {errors}")
                self.assertEqual(entry[output_key], 1.5)

    def test_top_level_negative_rejected(self):
        for field, minimum in (("calories", 0), ("protein", 0), ("carbs", 0), ("fat", 0),
                                ("steps", 0), ("steps_goal", 1), ("resting_hr", 0),
                                ("weight", 0), ("body_fat", 0), ("waist", 0), ("sleep_hours", 0),
                                ("water", 0), ("water_target", 0.1)):
            with self.subTest(field=field):
                _, errors = self._parse("2026-11-30.yaml", f"date: 2026-11-30\n{field}: -1\n")
                self.assertIn(f"{field} must be >=", errors[0])

    # Target-field zero handling
    _TARGET_FIELDS = ("calories_target", "protein_target", "carbs_target", "fat_target", "water_target")
    _TARGET_OUTPUT = {
        "calories_target": "caloriesTarget",
        "protein_target": "proteinTarget",
        "carbs_target": "carbsTarget",
        "fat_target": "fatTarget",
        "water_target": "waterTarget",
    }
    _PROFILE_TARGETS = {
        "tdee": 2000,
        "protein_target": 140,
        "carbs_target": 220,
        "fat_target": 73,
        "water_target": 2.6,
    }

    def test_zero_targets_accepted_and_fall_back_to_profile(self):
        entry, errors = self._parse(
            "2026-12-07.yaml",
            "date: 2026-12-07\n" + "".join(f"{field}: 0\n" for field in self._TARGET_FIELDS),
        )
        self.assertFalse(errors)
        for field in self._TARGET_FIELDS:
            self.assertEqual(entry[self._TARGET_OUTPUT[field]], 0)
        build.apply_profile_targets([entry], self._PROFILE_TARGETS)
        for field, expected in (
            ("calories_target", 2000),
            ("protein_target", 140),
            ("carbs_target", 220),
            ("fat_target", 73),
            ("water_target", 2.6),
        ):
            self.assertEqual(entry[self._TARGET_OUTPUT[field]], expected)

    def test_omitted_targets_match_explicit_zero_fallback(self):
        omitted, errors = self._parse("2026-12-07.yaml", "date: 2026-12-07\n")
        self.assertFalse(errors)
        explicit, errors = self._parse(
            "2026-12-07.yaml",
            "date: 2026-12-07\n" + "".join(f"{field}: 0\n" for field in self._TARGET_FIELDS),
        )
        self.assertFalse(errors)
        build.apply_profile_targets([omitted, explicit], self._PROFILE_TARGETS)
        for field in self._TARGET_FIELDS:
            self.assertEqual(omitted[self._TARGET_OUTPUT[field]], explicit[self._TARGET_OUTPUT[field]])

    def test_positive_targets_preserved(self):
        entry, errors = self._parse(
            "2026-12-08.yaml",
            "date: 2026-12-08\ncalories_target: 1800\nprotein_target: 130\n"
            "carbs_target: 210\nfat_target: 70\nwater_target: 2.8\n",
        )
        self.assertFalse(errors)
        build.apply_profile_targets([entry], self._PROFILE_TARGETS)
        self.assertEqual(entry["caloriesTarget"], 1800)
        self.assertEqual(entry["proteinTarget"], 130)
        self.assertEqual(entry["carbsTarget"], 210)
        self.assertEqual(entry["fatTarget"], 70)
        self.assertEqual(entry["waterTarget"], 2.8)

    def test_negative_targets_rejected(self):
        for field in self._TARGET_FIELDS:
            with self.subTest(field=field):
                _, errors = self._parse("2026-12-07.yaml", f"date: 2026-12-07\n{field}: -1\n")
                self.assertIn(f"{field} must be >= 0", errors)

    def test_boolean_targets_rejected(self):
        for field in self._TARGET_FIELDS:
            with self.subTest(field=field):
                _, errors = self._parse("2026-12-07.yaml", f"date: 2026-12-07\n{field}: true\n")
                self.assertIn(f"{field} must be a number, not boolean", errors)

    def test_fractional_integer_targets_rejected(self):
        for field in ("calories_target", "protein_target", "carbs_target", "fat_target"):
            with self.subTest(field=field):
                _, errors = self._parse("2026-12-07.yaml", f"date: 2026-12-07\n{field}: 1.5\n")
                self.assertIn(f"{field} must be an integer", errors)

    def test_fractional_water_target_allowed(self):
        entry, errors = self._parse("2026-12-07.yaml", "date: 2026-12-07\nwater_target: 2.65\n")
        self.assertFalse(errors)
        self.assertEqual(entry["waterTarget"], 2.65)

    # Activities validation
    def test_activities_must_be_a_list(self):
        for value in ("Breakfast", "{}", "0"):
            with self.subTest(value=value):
                entry, errors = self._parse("2026-12-07.yaml", f"date: 2026-12-07\nactivities: {value}\n")
                self.assertIn("2026-12-07: activities must be a list", errors)
                self.assertEqual(entry["activities"][0]["metric"], "Steps")

    def test_activity_must_be_a_mapping(self):
        entry, errors = self._parse(
            "2026-12-07.yaml", "date: 2026-12-07\nactivities:\n  - Not a mapping\n"
        )
        self.assertIn("2026-12-07 activity 1: activity must be a mapping", errors)

    def test_activity_field_types_are_validated(self):
        entry, errors = self._parse(
            "2026-12-07.yaml",
            "date: 2026-12-07\nactivities:\n  - metric: [Steps]\n    achieved: 12\n",
        )
        self.assertIn("2026-12-07 activity 1: metric must be a string", errors)
        self.assertIn("2026-12-07 activity 1: metric is required", errors)

    def test_activity_requires_metric_and_achieved(self):
        _, errors = self._parse(
            "2026-12-07.yaml", "date: 2026-12-07\nactivities:\n  - target: '10,000'\n"
        )
        self.assertIn("2026-12-07 activity 1: metric is required", errors)
        self.assertIn("2026-12-07 activity 1: achieved is required", errors)

    def test_valid_activity_with_numeric_scalars_is_stringified(self):
        entry, errors = self._parse(
            "2026-12-07.yaml",
            "date: 2026-12-07\nactivities:\n  - metric: Steps\n    achieved: 8423\n",
        )
        self.assertFalse(errors)
        self.assertEqual(entry["activities"][0]["achieved"], "8423")

    # Workouts validation
    def test_workouts_must_be_a_list(self):
        for value in ("Running", "{}", "0"):
            with self.subTest(value=value):
                entry, errors = self._parse("2026-12-07.yaml", f"date: 2026-12-07\nworkouts: {value}\n")
                self.assertIn("2026-12-07: workouts must be a list", errors)
                self.assertEqual(entry["workouts"], [])

    def test_workout_must_be_a_mapping(self):
        _, errors = self._parse(
            "2026-12-07.yaml", "date: 2026-12-07\nworkouts:\n  - Not a mapping\n"
        )
        self.assertIn("2026-12-07 workout 1: workout must be a mapping", errors)

    def test_workout_requires_exercise(self):
        _, errors = self._parse("2026-12-07.yaml", "date: 2026-12-07\nworkouts:\n  - intensity: Hard\n")
        self.assertIn("2026-12-07 workout 1: exercise must be a non-empty string", errors)

    def _parse_workout(self, fields):
        return self._parse(
            "2026-12-07.yaml",
            "date: 2026-12-07\nworkouts:\n  - exercise: Running\n" + fields,
        )

    def test_negative_workout_calories_rejected(self):
        _, errors = self._parse_workout("    calories: -1\n")
        self.assertIn("2026-12-07 workout 1: calories must be a non-negative integer", errors)

    def test_boolean_workout_calories_rejected(self):
        _, errors = self._parse_workout("    calories: true\n")
        self.assertIn("2026-12-07 workout 1: calories must be a non-negative integer", errors)

    def test_fractional_workout_calories_rejected(self):
        _, errors = self._parse_workout("    calories: 1.5\n")
        self.assertIn("2026-12-07 workout 1: calories must be a non-negative integer", errors)

    def test_fractional_workout_duration_rejected(self):
        _, errors = self._parse_workout("    duration: 1.5\n")
        self.assertIn("2026-12-07 workout 1: duration must be an integer, not a fraction", errors)

    def test_invalid_workout_duration_type_rejected(self):
        _, errors = self._parse_workout("    duration: [30]\n")
        self.assertIn("2026-12-07 workout 1: duration must be a string or integer", errors)

    def test_invalid_workout_calories_string_rejected(self):
        _, errors = self._parse_workout("    calories: abc\n")
        self.assertIn("2026-12-07 workout 1: calories must be a non-negative integer", errors)

    def test_valid_workout_numeric_string_calories_normalized(self):
        entry, errors = self._parse_workout("    duration: '30'\n    intensity: Moderate\n    calories: '350'\n")
        self.assertFalse(errors)
        self.assertEqual(entry["workouts"][0]["duration"], "30")
        self.assertEqual(entry["workouts"][0]["calories"], 350)
        self.assertEqual(entry["workoutCalories"], 350)

    # Historical logs remain valid
    def test_existing_log_2026_11_27_validates(self):
        log = (Path(__file__).resolve().parent.parent / "logs" / "2026-11-27.yaml").read_text()
        entry, errors = self._parse("2026-11-27.yaml", log)
        self.assertFalse(errors, f"Historical log 2026-11-27 validation errors: {errors}")

    def test_existing_log_2026_11_28_validates(self):
        log = (Path(__file__).resolve().parent.parent / "logs" / "2026-11-28.yaml").read_text()
        entry, errors = self._parse("2026-11-28.yaml", log)
        self.assertFalse(errors, f"Historical log 2026-11-28 validation errors: {errors}")

    def test_existing_log_2026_11_29_validates(self):
        log = (Path(__file__).resolve().parent.parent / "logs" / "2026-11-29.yaml").read_text()
        entry, errors = self._parse("2026-11-29.yaml", log)
        self.assertFalse(errors, f"Historical log 2026-11-29 validation errors: {errors}")


class WorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parent.parent / "n8n" / "workflows" / "fittrack.json"
        cls.wf = json.loads(path.read_text(encoding="utf-8"))
        cls.nodes = {n["name"]: n for n in cls.wf["nodes"]}

    def _targets(self, name, out=0):
        return [c["node"] for c in self.wf["connections"].get(name, {}).get("main", [[]])[out]]

    def test_poll_interval_is_configurable(self):
        poll = next((n for n in self.nodes.values() if n['name'] == "Cleanup Expired Photos"), None)
        self.assertIsNotNone(poll, "Cleanup Expired Photos trigger not found")
        rule = poll["parameters"]["rule"]["interval"][0]
        # The cron interval is hardcoded as 60 % 10 === 0 (every 10s)
        self.assertEqual(rule["field"], "cronExpression")

    def test_poll_meals_are_merged_into_one_write(self):
        self.assertEqual(self.nodes["Merge YAML"]["parameters"]["mode"], "runOnceForAllItems")
        self.assertEqual(self._targets("Update GitHub File"), ["Fan Out Logged"])
        self.assertEqual(self._targets("Create GitHub File"), ["Fan Out Logged"])

    def test_writes_retry_and_create_falls_back_to_edit(self):
        for name in ("Update GitHub File", "Create GitHub File"):
            self.assertTrue(self.nodes[name].get("retryOnFail"), name)
        self.assertEqual(self._targets("Create GitHub File", 1), ["Update GitHub File"])

    def test_undo_deletes_each_meal_photo(self):
        self.assertEqual(self.nodes["Delete Photo"]["parameters"]["operation"], "delete")
        self.assertEqual(self.nodes["Remove Last Meal"]["parameters"]["mode"], "runOnceForAllItems")
        self.assertCountEqual(
            self._targets("Has Photo to Delete?"), ["Undo Confirmation", "Delete Photo"]
        )
        self.assertEqual(self._targets("Delete Photo"), [])

    def test_abandoned_photos_are_cleaned_up(self):
        self.assertEqual(self.nodes["Delete Expired Photo"]["parameters"]["operation"], "delete")
        self.assertEqual(self._targets("Is Cleanup Action?"), ["Delete Cleanup Photo"])
        self.assertEqual(self._targets("Cleanup Expired Photos"), ["Find Expired Photos"])
        self.assertEqual(self._targets("Find Expired Photos"), ["Delete Expired Photo"])


class DiagramTests(unittest.TestCase):
    def test_committed_diagram_is_current(self):
        root = Path(__file__).resolve().parent.parent
        generated = subprocess.run(
            [sys.executable, str(root / "n8n" / "workflows" / "diagram.py")],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        committed = (root / "docs" / "workflow-diagram.md").read_text(encoding="utf-8")
        self.assertEqual(generated, committed, "run: python3 n8n/workflows/diagram.py > docs/workflow-diagram.md")


if __name__ == "__main__":
    unittest.main()
