"""Static and behavioral checks for the Phase 3B read-only tool exports."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / "n8n" / "workflows"

EXPORTS = {
    "daily_log": WORKFLOWS / "fittrack_get_daily_log.json",
    "summary": WORKFLOWS / "fittrack_get_summary.json",
    "history": WORKFLOWS / "fittrack_get_history.json",
    "calendar": WORKFLOWS / "fittrack_get_calendar.json",
}
EXPECTED_NAMES = {
    "daily_log": "FT - get daily_log",
    "summary": "FT - get summary",
    "history": "FT - get history",
    "calendar": "FT - get calendar",
}
SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"accessToken\s*[:=]"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def load(kind):
    return json.loads(EXPORTS[kind].read_text(encoding="utf-8"))


class Phase3BExportTests(unittest.TestCase):
    def test_exports_are_valid_json_with_expected_names(self):
        for kind, path in EXPORTS.items():
            self.assertTrue(path.is_file(), path)
            workflow = load(kind)
            self.assertEqual(workflow["name"], EXPECTED_NAMES[kind])
            self.assertFalse(workflow.get("active"), "sub-workflows must stay inactive")
            self.assertEqual(workflow["settings"]["executionOrder"], "v1")
            self.assertTrue(workflow["nodes"])
            self.assertTrue(workflow["connections"])

    def test_trigger_accepts_callers(self):
        for kind in EXPORTS:
            triggers = [n for n in load(kind)["nodes"]
                        if n["type"] == "n8n-nodes-base.executeWorkflowTrigger"]
            self.assertEqual(len(triggers), 1, kind)
            self.assertEqual(triggers[0]["parameters"]["inputSource"], "passthrough")

    def test_connections_reference_existing_nodes(self):
        for kind, workflow in ((k, load(k)) for k in EXPORTS):
            names = {n["name"] for n in workflow["nodes"]}
            for source, spec in workflow["connections"].items():
                self.assertIn(source, names, f"{kind}: connection source {source}")
                for branch in spec.get("main", []):
                    for link in branch:
                        self.assertIn(link["node"], names, f"{kind}: target {link['node']}")

    def test_history_and_calendar_loop_over_dates(self):
        for kind in ("history", "calendar"):
            splits = [n for n in load(kind)["nodes"]
                      if n["type"] == "n8n-nodes-base.splitInBatches"]
            self.assertEqual(len(splits), 1, kind)
            self.assertEqual(splits[0]["parameters"]["batchSize"], 1, kind)

    def test_no_secrets_in_exports(self):
        for kind, path in EXPORTS.items():
            text = path.read_text(encoding="utf-8")
            for pattern in SECRET_PATTERNS:
                self.assertIsNone(pattern.search(text), f"{kind} leaks a secret")

    def test_reuses_phase3a_subworkflows(self):
        # Tools must call the shared Phase 3A workflows, not re-implement HTTP/YAML.
        for kind in EXPORTS:
            types = [n["type"] for n in load(kind)["nodes"]]
            self.assertNotIn("n8n-nodes-base.httpRequest", types, f"{kind} must not call GitHub directly")
            self.assertIn("n8n-nodes-base.executeWorkflow", types, kind)

    def test_docs_cover_contracts(self):
        docs = {
            "workflow-get-daily-log.md": ["FILE_NOT_FOUND", "date", "content"],
            "workflow-get-summary.md": ["calories_target", "net_calories", "INVALID_INPUT"],
            "workflow-get-history.md": ["start_date", "limit", "warnings"],
            "workflow-get-calendar.md": ["year", "month", "available_dates"],
        }
        for filename, required in docs.items():
            path = ROOT / "docs" / filename
            self.assertTrue(path.is_file(), path)
            text = path.read_text(encoding="utf-8")
            for phrase in required:
                self.assertIn(phrase, text, f"{filename} is missing {phrase}")

    @unittest.skipUnless(shutil.which("node"), "node is required to execute the Code nodes")
    def test_code_nodes_match_harness(self):
        result = subprocess.run(
            [shutil.which("node"), str(ROOT / "tests" / "phase3b_harness.mjs")],
            capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()