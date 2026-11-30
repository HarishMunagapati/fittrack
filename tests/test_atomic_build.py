import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import build  # noqa: E402


class AtomicBuildTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self._old_cwd = os.getcwd()
        os.chdir(self.root)

    def tearDown(self):
        os.chdir(self._old_cwd)
        self._tmp.cleanup()

    def write_originals(self):
        self.root.joinpath("data.json").write_text("old data\n", encoding="utf-8")
        self.root.joinpath("profile.json").write_text("old profile\n", encoding="utf-8")

    def assert_originals(self):
        self.assertEqual(self.root.joinpath("data.json").read_text(encoding="utf-8"), "old data\n")
        self.assertEqual(self.root.joinpath("profile.json").read_text(encoding="utf-8"), "old profile\n")

    def assert_no_temporary_files(self):
        self.assertEqual(
            sorted(p.name for p in self.root.iterdir()),
            ["data.json", "profile.json"],
        )

    def test_replaces_both_outputs_after_generating_them(self):
        self.write_originals()
        self.root.joinpath("data.json").chmod(0o640)
        self.root.joinpath("profile.json").chmod(0o600)

        build.write_outputs([{"date": "2026-11-30"}], {"tdee": 2000})

        self.assertEqual(json.loads(self.root.joinpath("data.json").read_text()), [{"date": "2026-11-30"}])
        self.assertEqual(json.loads(self.root.joinpath("profile.json").read_text()), {"tdee": 2000})
        self.assertEqual(self.root.joinpath("data.json").stat().st_mode & 0o777, 0o640)
        self.assertEqual(self.root.joinpath("profile.json").stat().st_mode & 0o777, 0o600)
        self.assert_no_temporary_files()

    def test_profile_serialization_failure_preserves_both_outputs(self):
        self.write_originals()
        invalid_profile = {"bad": {1, 2}}

        with mock.patch.object(build.os, "replace", wraps=os.replace) as replace:
            with self.assertRaises(TypeError):
                build.write_outputs([{"new": True}], invalid_profile)

        replace.assert_not_called()
        self.assert_originals()
        self.assert_no_temporary_files()

    def test_second_replacement_failure_rolls_back_first_output(self):
        self.write_originals()
        real_replace = os.replace

        def fail_second_replace(src, dst):
            if Path(dst).name == "profile.json" and Path(src).suffix == ".tmp":
                raise OSError("simulated profile replacement failure")
            return real_replace(src, dst)

        with mock.patch.object(build.os, "replace", side_effect=fail_second_replace):
            with self.assertRaisesRegex(OSError, "simulated profile replacement failure"):
                build.write_outputs([{"new": True}], {"new": True})

        self.assert_originals()
        self.assert_no_temporary_files()

    def test_first_replacement_failure_preserves_both_outputs(self):
        self.write_originals()
        real_replace = os.replace

        def fail_first_replace(src, dst):
            if Path(dst).name == "data.json":
                raise OSError("simulated data replacement failure")
            return real_replace(src, dst)

        with mock.patch.object(build.os, "replace", side_effect=fail_first_replace):
            with self.assertRaisesRegex(OSError, "simulated data replacement failure"):
                build.write_outputs([{"new": True}], {"new": True})

        self.assert_originals()
        self.assert_no_temporary_files()

    def test_second_replacement_failure_restores_initially_missing_outputs(self):
        real_replace = os.replace

        def fail_second_replace(src, dst):
            if Path(dst).name == "profile.json" and Path(src).suffix == ".tmp":
                raise OSError("simulated profile replacement failure")
            return real_replace(src, dst)

        with mock.patch.object(build.os, "replace", side_effect=fail_second_replace):
            with self.assertRaisesRegex(OSError, "simulated profile replacement failure"):
                build.write_outputs([{"new": True}], {"new": True})

        self.assertFalse(self.root.joinpath("data.json").exists())
        self.assertFalse(self.root.joinpath("profile.json").exists())
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
