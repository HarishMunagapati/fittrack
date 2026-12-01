"""Static and behavioral checks for the Phase 3A n8n workflow exports."""
import json
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKFLOWS = ROOT / "n8n" / "workflows"

EXPORTS = {
    "read": WORKFLOWS / "fittrack_github_read.json",
    "yaml": WORKFLOWS / "fittrack_yaml.json",
    "write": WORKFLOWS / "fittrack_github_write.json",
}
EXPECTED_NAMES = {
    "read": "FT - GitHub Read",
    "yaml": "FT - YAML",
    "write": "FT - GitHub Write",
}
ERROR_CODES = {
    "read": ["FILE_NOT_FOUND", "GITHUB_AUTH_ERROR", "GITHUB_PERMISSION_ERROR",
             "GITHUB_NETWORK_ERROR", "GITHUB_API_ERROR", "INVALID_INPUT"],
    "write": ["GITHUB_SHA_CONFLICT", "GITHUB_AUTH_ERROR", "GITHUB_PERMISSION_ERROR",
              "GITHUB_NETWORK_ERROR", "GITHUB_API_ERROR", "INVALID_INPUT"],
    "yaml": ["YAML_PARSE_ERROR", "VALIDATION_ERROR", "INVALID_INPUT"],
}
SECRET_PATTERNS = [
    re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"accessToken\s*[:=]"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
]


def load(kind):
    return json.loads(EXPORTS[kind].read_text(encoding="utf-8"))


class WorkflowExportTests(unittest.TestCase):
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
            self.assertIn(triggers[0]["name"], load(kind)["connections"])

    def test_read_and_write_route_on_mode_and_operation(self):
        read = load("read")
        self.assertEqual(len(read["nodes"]), 6)
        self.assertEqual(
            {n["parameters"]["method"] for n in read["nodes"]
             if n["type"] == "n8n-nodes-base.httpRequest"},
            {"GET"},
        )
        write = load("write")
        self.assertEqual(len(write["nodes"]), 6)
        self.assertEqual(
            {n["parameters"]["method"] for n in write["nodes"]
             if n["type"] == "n8n-nodes-base.httpRequest"},
            {"PUT"},
        )
        for workflow, expression in ((read, "=== 'file'"), (write, "=== 'update'")):
            routing = [n for n in workflow["nodes"] if n["type"] == "n8n-nodes-base.if"]
            self.assertEqual(len(routing), 1)
            self.assertIn(expression, routing[0]["parameters"]["conditions"]["boolean"][0]["value1"])

    def test_http_nodes_use_github_credential_without_retry(self):
        for kind in ("read", "write"):
            for node in load(kind)["nodes"]:
                if node["type"] != "n8n-nodes-base.httpRequest":
                    continue
                params = node["parameters"]
                self.assertEqual(params["authentication"], "predefinedCredentialType", node["name"])
                self.assertEqual(params["nodeCredentialType"], "githubApi", node["name"])
                self.assertEqual(node["credentials"]["githubApi"]["id"], "github-cred-id", node["name"])
                self.assertEqual(node["onError"], "continueRegularOutput", node["name"])
                self.assertIs(node["retryOnFail"], False, node["name"])
                response = params["options"]["response"]["response"]
                self.assertTrue(response["fullResponse"], node["name"])
                self.assertTrue(response["neverError"], node["name"])
        for node in load("write")["nodes"]:
            if node["type"] == "n8n-nodes-base.httpRequest":
                self.assertTrue(node["parameters"]["sendBody"], node["name"])
                self.assertIn("JSON.stringify($json.body)", node["parameters"]["jsonBody"], node["name"])

    def test_workflow_code_contains_contract_error_codes(self):
        for kind, codes in ERROR_CODES.items():
            code = "\n".join(
                node["parameters"].get("jsCode", "")
                for node in load(kind)["nodes"]
                if node["type"] == "n8n-nodes-base.code"
            )
            for error_code in codes:
                self.assertIn(error_code, code, f"{kind} is missing {error_code}")

    def test_yaml_code_is_self_contained(self):
        code = load("yaml")["nodes"][1]["parameters"]["jsCode"]
        self.assertNotIn("require(", code)
        self.assertNotIn("js-yaml", code)
        self.assertIn("Object.create(null)", code, "parsed mappings must not inherit Object.prototype")

    def test_exports_contain_no_secrets(self):
        for kind, path in EXPORTS.items():
            text = path.read_text(encoding="utf-8")
            for pattern in SECRET_PATTERNS:
                self.assertIsNone(pattern.search(text), f"{kind} contains a secret-like value")

    def test_docs_cover_contracts(self):
        docs = {
            "workflow-github-read.md": ["FILE_NOT_FOUND", "exists", "sha", "retryable", "github-cred-id"],
            "workflow-yaml-parse-serialize.md": ["YAML_PARSE_ERROR", "VALIDATION_ERROR", "schema", "serialize"],
            "workflow-github-write.md": ["GITHUB_SHA_CONFLICT", "created", "updated", "commit_url", "retryOnFail"],
            "phase-3a-test-report.md": ["2.45.7", "not tested", "GITHUB_SHA_CONFLICT"],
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
            [shutil.which("node"), str(ROOT / "tests" / "workflow_harness.mjs")],
            capture_output=True,
            text=True,
            timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
