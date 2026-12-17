"""Offline runner regressions. No Azure or model calls. Run with workshop Python."""
from contextlib import redirect_stdout, redirect_stderr
from datetime import datetime, timedelta, timezone
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("validation_runner", ROOT / "scripts/readiness/validation_runner.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name).resolve()
        self.modules_dir = self.root / "website/data/modules"
        self.modules_dir.mkdir(parents=True)
        self.module = {"id": "T1-01", "availability": "available", "notebooks": ["azure-ai-agents/example.ipynb"], "requires": ["RC-LOCAL"]}
        self.mapping = {"schemaVersion": 1, "checks": [{"id": "RC-LOCAL", "modules": ["T1-01"]}]}
        self.readiness = {"schemaVersion": 1, "mode": "live", "generatedAt": datetime.now(timezone.utc).isoformat(),
                          "checks": [{"id": "RC-LOCAL", "status": "PASS", "modules": ["T1-01"]}]}
        self.write(self.modules_dir / "T1-01.json", self.module)
        self.write(self.root / "website/data/readiness-mapping.json", self.mapping)
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        self.notebook = self.root / "azure-ai-agents/example.ipynb"
        self.write(self.notebook, {"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5})

    def tearDown(self):
        self.temp.cleanup()

    def write(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(value), encoding="utf-8")

    def catalog(self):
        return runner.load_catalog(self.root, self.modules_dir, self.root / "website/data/readiness-mapping.json")

    def plan(self, readiness=None):
        modules, checks, requirements = self.catalog()
        item = runner.discover(self.root, modules, ["azure-ai-agents"], None, False, False)[0]
        values = {key: {"status": value, "modules": {"T1-01", "T1-02"}} for key, value in (readiness or {}).items()}
        return runner.plan_item(item, modules, requirements, values, "")

    def run_main(self, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            code = runner.main(["--repo-root", str(self.root), "--run-directory", str(self.root / "run"), *args])
        report_path = self.root / "run/WORKSHOP-VALIDATION-REPORT.json"
        return code, json.loads(report_path.read_text()) if report_path.exists() else None, output.getvalue()

    def test_missing_failed_unknown_skipped_prerequisites_skip(self):
        for status in (None, "FAIL", "UNKNOWN", "SKIP"):
            result = self.plan({"RC-LOCAL": status} if status else {})
            self.assertEqual(result["status"], "SKIP")
            self.assertFalse(result["pass"])
            self.assertIn("RC-LOCAL", result["reason"])

    def test_mapping_union_prevents_empty_requires_bypass(self):
        self.module["requires"] = []
        self.write(self.modules_dir / "T1-01.json", self.module)
        self.assertEqual(self.plan()["status"], "SKIP")
        self.assertEqual(self.plan({"RC-LOCAL": "PASS"})["status"], "READY")

    def test_available_readiness_bootstrap_needs_no_prior_readiness(self):
        modules = {"T0-01": {"availability": "available"}}
        item = {"item": "foundations/0-readiness-check.ipynb", "kind": "notebook", "modules": ["T0-01"], "reason": ""}
        result = runner.plan_item(item, modules, {"T0-01": set()}, {}, "Readiness report missing")
        self.assertEqual(result["status"], "READY")
        modules["T0-01"]["availability"] = "planned"
        self.assertEqual(runner.plan_item(item, modules, {"T0-01": set()}, {}, "")["status"], "SKIP")

    def test_empty_prerequisite_exception_is_only_the_bootstrap_path(self):
        modules = {"T0-01": {"availability": "available"}}
        item = {"item": "foundations/arbitrary.ipynb", "kind": "notebook", "modules": ["T0-01"], "reason": ""}
        self.assertEqual(runner.plan_item(item, modules, {"T0-01": set()}, {}, "")["status"], "SKIP")

    def test_unknown_requirement_is_config_error(self):
        self.module["requires"] = ["RC-NOT-DEFINED"]
        self.write(self.modules_dir / "T1-01.json", self.module)
        self.assertEqual(self.run_main("--dry-run")[0], 2)

    def test_demo_cannot_authorize_execution(self):
        self.readiness["mode"] = "demo"
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        with patch.object(runner.subprocess, "run") as command:
            self.assertEqual(self.run_main()[0], 2)
            command.assert_not_called()

    def test_dry_run_never_executes_or_passes(self):
        with patch.object(runner.subprocess, "run") as command:
            code, report, _ = self.run_main("--dry-run")
            command.assert_not_called()
        self.assertEqual(code, 0)
        self.assertFalse(report["passed"])
        self.assertEqual(report["counts"], {"PASS": 0, "FAIL": 0, "SKIP": 0, "READY": 1})

    def test_missing_report_is_incomplete_not_pass(self):
        (self.root / ".readiness/readiness.json").unlink()
        code, report, _ = self.run_main()
        self.assertEqual(code, 3)
        self.assertEqual(report["outcome"], "INCOMPLETE")

    def test_old_or_future_readiness_does_not_authorize(self):
        _, checks, _ = self.catalog()
        for hours in (-25, 1):
            self.readiness["generatedAt"] = (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat()
            self.write(self.root / ".readiness/readiness.json", self.readiness)
            values, reason = runner.load_readiness(self.root / ".readiness/readiness.json", checks, False, 24)
            self.assertEqual(values, {})
            self.assertIn("stale", reason)

    def test_duplicate_check_is_config_error(self):
        self.readiness["checks"] *= 2
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        self.assertEqual(self.run_main("--dry-run")[0], 2)

    def test_selected_readiness_does_not_authorize_another_module(self):
        self.readiness["checks"][0]["modules"] = ["T2-01"]
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        code, report, _ = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("OUT-OF-SCOPE", report["results"][0]["reason"])

    def test_readiness_without_scope_is_rejected(self):
        self.readiness["checks"][0].pop("modules")
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        self.assertEqual(self.run_main("--dry-run")[0], 2)

    def test_global_selected_scope_also_limits_pass(self):
        self.readiness["selectedModules"] = ["T2-01"]
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        code, report, _ = self.run_main()
        self.assertEqual(code, 3)
        self.assertIn("OUT-OF-SCOPE", report["results"][0]["reason"])

    def test_unmapped_notebook_is_not_executed(self):
        self.write(self.root / "azure-ai-agents/unowned.ipynb", {"cells": []})
        code, report, _ = self.run_main("--dry-run")
        self.assertEqual(code, 0)
        unowned = next(x for x in report["results"] if "unowned" in x["item"])
        self.assertEqual(unowned["status"], "SKIP")
        self.assertEqual(unowned["modules"], [])

    def test_missing_available_notebook_fails(self):
        self.notebook.unlink()
        code, report, _ = self.run_main("--dry-run")
        self.assertEqual(code, 1)
        self.assertEqual(report["results"][0]["status"], "FAIL")

    def test_missing_planned_notebook_skips(self):
        self.module["availability"] = "planned"
        self.write(self.modules_dir / "T1-01.json", self.module)
        self.notebook.unlink()
        code, report, _ = self.run_main()
        self.assertEqual(code, 3)
        self.assertEqual(report["results"][0]["status"], "SKIP")

    def test_selection_and_all_new_folders(self):
        for index, area in enumerate(runner.DEFAULT_AREAS):
            if area in {"azure-ai-agents", "byouc", "AgentOps"}:
                continue
            module_id = f"T2-{index:02d}"
            module = {"id": module_id, "availability": "available", "notebooks": [f"{area}/fixture.ipynb"], "requires": ["RC-LOCAL"]}
            self.write(self.modules_dir / f"{module_id}.json", module)
            self.write(self.root / area / "fixture.ipynb", {"cells": []})
        modules, _, _ = self.catalog()
        all_items = runner.discover(self.root, modules, list(runner.DEFAULT_AREAS), None, False, False)
        self.assertEqual(len(all_items), 10)
        selected = runner.discover(self.root, modules, list(runner.DEFAULT_AREAS), ["T1-01"], False, False)
        self.assertEqual(len(selected), 1)
        self.assertEqual(selected[0]["modules"], ["T1-01"])

    def test_catalog_path_escape_rejected(self):
        for path in ("../escape.ipynb", "C:/escape.ipynb", "scripts/escape.ipynb"):
            with self.assertRaises(ValueError):
                runner.repo_path(self.root, path)

    def test_shared_notebook_uses_all_owners_requirements(self):
        other = dict(self.module, id="T1-02", requires=["RC-OTHER"])
        self.write(self.modules_dir / "T1-02.json", other)
        self.mapping["checks"].append({"id": "RC-OTHER", "modules": ["T1-02"]})
        self.write(self.root / "website/data/readiness-mapping.json", self.mapping)
        result = self.plan({"RC-LOCAL": "PASS"})
        self.assertEqual(result["status"], "SKIP")
        self.assertIn("RC-OTHER", result["reason"])

    def test_process_failure_report_and_source_unchanged(self):
        original = self.notebook.read_bytes()
        with patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)):
            code, report, _ = self.run_main()
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"]["FAIL"], 1)
        self.assertTrue(report["results"][0]["sourceUnchanged"])
        self.assertEqual(original, self.notebook.read_bytes())

    def test_direct_nbconvert_has_separate_startup_allowance(self):
        result = self.plan({"RC-LOCAL": "PASS"})
        with patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as command:
            runner.execute_item(result, self.root, self.root / "execution", "fixture", 30, 180)
        args, kwargs = command.call_args
        self.assertEqual(args[0][1:3], ["-m", "nbconvert"])
        self.assertIn("--ExecutePreprocessor.startup_timeout=180", args[0])
        self.assertEqual(kwargs["timeout"], 240)

    def test_running_report_cannot_claim_pass(self):
        result = self.plan({"RC-LOCAL": "PASS"})
        result.update(status="PASS", **{"pass": True})
        report = runner.write_reports([result], self.root, self.root / "report.md", self.root / "report.json", "now", False, 2)
        self.assertEqual(report["outcome"], "RUNNING")
        self.assertFalse(report["passed"])
        self.assertIsNone(report["completedAt"])

    def test_report_cannot_overwrite_source(self):
        original = self.notebook.read_bytes()
        code, _, _ = self.run_main("--dry-run", "--report-path", str(self.notebook))
        self.assertEqual(code, 2)
        self.assertEqual(original, self.notebook.read_bytes())

    def test_graceful_skip_output_is_not_pass(self):
        self.write(self.root / "copy.ipynb", {"cells": [{"outputs": [{"output_type": "stream", "text": "SKIP: optional prerequisite unavailable\n"}]}]})
        self.assertTrue(runner.notebook_skip(self.root / "copy.ipynb"))

    def test_hosted_zero_exit_with_skip_marker_is_not_pass(self):
        script = self.root / "hosted-agents/example/test_local.py"
        script.parent.mkdir(parents=True)
        script.write_text("print('SKIP: fixture prerequisite')", encoding="utf-8")
        result = {"item": "hosted-agents/example/test_local.py", "kind": "hosted-test", "status": "READY"}

        def fake_command(command, **kwargs):
            kwargs["stdout"].write("SKIP: fixture prerequisite\n")
            kwargs["stdout"].flush()
            return subprocess.CompletedProcess(command, 0)

        with patch.object(runner.subprocess, "run", side_effect=fake_command):
            result = runner.execute_item(result, self.root, self.root / "execution", "fixture", 1)
        self.assertEqual(result["status"], "SKIP")
        self.assertFalse(result["pass"])

    def test_pytest_skips_are_not_full_pass(self):
        path = self.root / "pytest.log"
        path.write_text("3 passed, 1 skipped in 0.12s\n", encoding="utf-8")
        self.assertTrue(runner.log_skip(path, pytest=True))


    def add_model_evidence(self, receipt=None):
        self.mapping["checks"].append({"id": "RC-MODEL-CHAT", "modules": ["T1-01"]})
        self.write(self.root / "website/data/readiness-mapping.json", self.mapping)
        check = {"id": "RC-MODEL-CHAT", "status": "PASS", "modules": ["T1-01"]}
        if receipt is not None:
            check["modelPolicy"] = receipt
        self.readiness["checks"].append(check)
        self.write(self.root / ".readiness/readiness.json", self.readiness)

    def current_model_context(self):
        return runner.model_policy.model_policy_context(runner.model_policy.read_env(self.root / ".env"))

    def test_legacy_model_receipt_never_starts_execution(self):
        self.add_model_evidence()
        with patch.object(runner.subprocess, "run") as command:
            code, report, _ = self.run_main()
        command.assert_not_called()
        self.assertEqual(code, 3)
        self.assertEqual(report["counts"]["SKIP"], 1)
        self.assertIn("STALE-MODEL-CONFIG", report["results"][0]["reason"])

    def test_old_policy_or_changed_model_route_never_starts_execution(self):
        receipt = self.current_model_context()
        receipt["version"] = "superseded-policy"
        self.add_model_evidence(receipt)
        with patch.object(runner.subprocess, "run") as command:
            code, report, _ = self.run_main()
        command.assert_not_called()
        self.assertEqual(code, 3)
        self.assertIn("STALE-MODEL-CONFIG", report["results"][0]["reason"])

    def test_changed_claude_role_invalidates_cached_environment_pass(self):
        receipt = self.current_model_context()
        self.mapping["checks"].append({"id": "RC-ENV", "modules": ["T1-01"]})
        self.write(self.root / "website/data/readiness-mapping.json", self.mapping)
        self.readiness["checks"].append({"id": "RC-ENV", "status": "PASS", "modules": ["T1-01"], "modelPolicy": receipt})
        self.write(self.root / ".readiness/readiness.json", self.readiness)
        with patch.dict(runner.model_policy.os.environ, {"CLAUDE_MODEL_DEPLOYMENT_NAME": "claude-sonnet-5"}):
            with patch.object(runner.subprocess, "run") as command:
                code, report, _ = self.run_main()
        command.assert_not_called()
        self.assertEqual(code, 3)
        self.assertIn("RC-ENV=STALE-MODEL-CONFIG", report["results"][0]["reason"])

    def test_matching_model_receipt_allows_existing_execution_path(self):
        self.add_model_evidence(self.current_model_context())
        with patch.object(runner.subprocess, "run", return_value=subprocess.CompletedProcess([], 1)) as command:
            code, report, _ = self.run_main()
        command.assert_called_once()
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"]["FAIL"], 1)
        self.assertNotIn("STALE-MODEL-CONFIG", report["results"][0]["reason"])

    def test_dry_run_does_not_require_a_model_receipt(self):
        self.add_model_evidence()
        with patch.object(runner.subprocess, "run") as command:
            code, report, _ = self.run_main("--dry-run")
        command.assert_not_called()
        self.assertEqual(code, 0)
        self.assertEqual(report["counts"]["READY"], 1)

    def test_model_settings_rechecked_before_each_item(self):
        self.add_model_evidence(self.current_model_context())
        second = "azure-ai-agents/second.ipynb"
        self.write(self.root / second, {"cells": [], "metadata": {}, "nbformat": 4, "nbformat_minor": 5})
        self.module["notebooks"].append(second)
        self.write(self.modules_dir / "T1-01.json", self.module)
        def change_config(command, **kwargs):
            runner.model_policy.os.environ["FOUNDRY_MODEL"] = "gpt-5.4"
            return subprocess.CompletedProcess(command, 1)
        with patch.dict(runner.model_policy.os.environ):
            with patch.object(runner.subprocess, "run", side_effect=change_config) as command:
                code, report, _ = self.run_main()
        command.assert_called_once()
        self.assertEqual(code, 1)
        self.assertEqual(report["counts"]["FAIL"], 1)
        self.assertEqual(report["counts"]["SKIP"], 1)
        self.assertIn("STALE-MODEL-CONFIG", report["results"][1]["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
