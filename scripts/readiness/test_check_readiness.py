"""Offline behavioral tests for privacy and fail-closed readiness checks.

Run: python -m unittest discover -s scripts/readiness -p test_check_readiness.py -v
No test authenticates, calls a service, or changes Azure configuration.
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

SPEC = importlib.util.spec_from_file_location("check_readiness", Path(__file__).with_name("check_readiness.py"))
readiness = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(readiness)

SUBSCRIPTION = "11111111-1111-1111-1111-111111111111"
TENANT = "22222222-2222-2222-2222-222222222222"
OTHER_TENANT = "33333333-3333-3333-3333-333333333333"
ENV = {
    "AZURE_SUBSCRIPTION_ID": SUBSCRIPTION,
    "TENANT_ID": TENANT,
    "PROJECT_RESOURCE_ID": f"/subscriptions/{SUBSCRIPTION}/resourceGroups/fixture-rg/providers/Microsoft.CognitiveServices/accounts/fixture-account/projects/fixture-project",
    "FOUNDRY_PROJECT_ENDPOINT": "https://fixture-account.services.ai.azure.com/api/projects/fixture-project",
    "AZURE_AI_MODEL_DEPLOYMENT_NAME": "fixture-chat",
    "FOUNDRY_MODEL": "fixture-chat",
    "AZURE_AI_SEARCH_ENDPOINT": "https://fixture-search.search.windows.net",
}


def mapping(*ids):
    return {"schemaVersion": 1, "checks": [
        {"id": cid, "title": cid, "modules": ["T1-01"], "description": "Fixture probe", "remediation": "Fixture next step"}
        for cid in ids
    ]}


class ReadinessTests(unittest.TestCase):
    def test_command_failure_hides_raw_cli_output(self):
        secret = "SECRET_ACCESS_TOKEN_fixture"
        with patch.object(readiness.subprocess, "run", return_value=SimpleNamespace(returncode=1, stdout=secret, stderr=secret + ENV["PROJECT_RESOURCE_ID"])):
            with self.assertRaises(readiness.ProbeError) as caught:
                readiness.Probes(ENV).command(["fake", "read"])
        self.assertNotIn(secret, str(caught.exception))
        self.assertNotIn(SUBSCRIPTION, str(caught.exception))

    def test_timeout_hides_arguments_and_output(self):
        secret = "SECRET_IN_COMMAND_fixture"
        timeout = subprocess.TimeoutExpired(["fake", secret], 1, output=secret, stderr=secret)
        with patch.object(readiness.subprocess, "run", side_effect=timeout):
            with self.assertRaises(readiness.ProbeError) as caught:
                readiness.Probes(ENV).command(["fake", secret])
        self.assertNotIn(secret, str(caught.exception))

    def test_demo_does_not_run_any_probe(self):
        with patch.object(readiness.Probes, "login", side_effect=AssertionError("login called")), patch.object(readiness, "pin_check", side_effect=AssertionError("pins called")), patch.object(readiness, "optional_check", side_effect=AssertionError("optional called")):
            report = readiness.evaluate(Path("unused"), mapping("RC-PINS", "RC-AZURE-LOGIN", "RC-STORAGE-NETWORK", "RC-DOCKER"), {}, demo=True)
        self.assertEqual(report["mode"], "demo")
        self.assertTrue(all("SYNTHETIC DEMO" in c["message"] for c in report["checks"]))
        self.assertEqual(report["checks"][2]["status"], "UNKNOWN")

    def test_offline_does_not_launch_commands(self):
        with patch.object(readiness.Probes, "command", side_effect=AssertionError("external command called")) as command:
            report = readiness.evaluate(Path("unused"), mapping("RC-AZURE-LOGIN", "RC-FOUNDRY-ENDPOINT", "RC-DOCKER"), ENV, offline=True)
        command.assert_not_called()
        self.assertEqual(report["mode"], "live")
        self.assertTrue(report["offline"])
        self.assertTrue(all(c["status"] != "PASS" for c in report["checks"]))

    def test_tenant_mismatch_prevents_all_downstream_cloud_probes(self):
        def command(args, **kwargs):
            self.assertIn("account", args)
            self.assertIn("show", args)
            return {"id": SUBSCRIPTION, "tenantId": OTHER_TENANT, "state": "Enabled"}
        with patch.object(readiness.shutil, "which", return_value="fake-az"), patch.object(readiness.Path, "is_file", return_value=True), patch.object(readiness.Probes, "command", side_effect=command) as calls:
            report = readiness.evaluate(Path("unused"), mapping("RC-FOUNDRY-ENDPOINT", "RC-MODEL-CHAT", "RC-RBAC", "RC-SEARCH", "RC-AZURE-LOGIN"), ENV)
        self.assertEqual(calls.call_count, 1)
        self.assertEqual(report["checks"][-1]["status"], "FAIL")
        self.assertTrue(all(c["status"] != "PASS" for c in report["checks"]))
        self.assertNotIn(SUBSCRIPTION, json.dumps(report))
        self.assertNotIn(OTHER_TENANT, json.dumps(report))

    def test_endpoint_mismatch_prevents_even_signin_inspection(self):
        env = dict(ENV, FOUNDRY_PROJECT_ENDPOINT="https://other-account.services.ai.azure.com/api/projects/fixture-project")
        with patch.object(readiness.Probes, "command") as command:
            status, _ = readiness.Probes(env).login()
        command.assert_not_called()
        self.assertEqual(status, "FAIL")

    def test_login_runs_before_endpoint_regardless_of_mapping_order(self):
        observed = []
        def command(args, **kwargs):
            if "account" in args and "show" in args:
                observed.append("login")
                return {"id": SUBSCRIPTION, "tenantId": TENANT, "state": "Enabled"}
            observed.append("endpoint")
            self.assertEqual(observed, ["login", "endpoint"])
            return {"data": []}
        with patch.object(readiness.shutil, "which", return_value="fake-az"), patch.object(readiness.Path, "is_file", return_value=True), patch.object(readiness.Probes, "command", side_effect=command):
            report = readiness.evaluate(Path("unused"), mapping("RC-FOUNDRY-ENDPOINT", "RC-AZURE-LOGIN"), ENV)
        self.assertEqual(observed, ["login", "endpoint"])
        self.assertTrue(all(c["status"] == "PASS" for c in report["checks"]))

    def test_unexpected_exception_is_not_copied_to_report(self):
        with patch.object(readiness.Probes, "login", side_effect=RuntimeError("SECRET_fixture " + SUBSCRIPTION)):
            report = readiness.evaluate(Path("unused"), mapping("RC-AZURE-LOGIN"), ENV)
        self.assertEqual(report["checks"][0]["status"], "UNKNOWN")
        self.assertNotIn("SECRET_fixture", json.dumps(report))
        self.assertNotIn(SUBSCRIPTION, json.dumps(report))

    def test_lock_markers_skip_inapplicable_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "requirements.txt").write_text('present==1.2 ; python_version >= "3"\nabsent==9.9 ; python_version < "3"\n', encoding="utf-8")
            with patch.object(readiness.metadata, "version", return_value="1.2") as version:
                status, message = readiness.pin_check(root)
        self.assertEqual(status, "PASS")
        version.assert_called_once_with("present")
        self.assertIn("1 applicable", message)

    def test_missing_and_mismatched_lock_pins_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "requirements.txt").write_text("missing==1.0\nmismatch==2.0\n", encoding="utf-8")
            def version(package):
                if package == "missing":
                    raise readiness.metadata.PackageNotFoundError(package)
                return "1.0"
            with patch.object(readiness.metadata, "version", side_effect=version):
                status, message = readiness.pin_check(root)
        self.assertEqual(status, "FAIL")
        self.assertIn("1 missing and 1 mismatched", message)

    def test_unknown_optional_access_never_becomes_pass_from_config(self):
        status, _ = readiness.optional_check("RC-M365-CONSENT", {"M365_TENANT_ID": TENANT}, readiness.Probes(ENV))
        self.assertEqual(status, "UNKNOWN")
        status, _ = readiness.optional_check("RC-M365-CONSENT", {}, readiness.Probes(ENV))
        self.assertEqual(status, "SKIP")

    def test_restricted_storage_network_is_not_a_pass(self):
        probes = readiness.Probes(ENV)
        connection = {"properties": {"target": "https://fixturestorage.blob.core.windows.net"}}
        account = {"name": "fixturestorage", "publicNetworkAccess": "Disabled", "networkRuleSet": {"defaultAction": "Deny", "bypass": "AzureServices"}}
        with patch.object(probes, "cli", return_value=[account]):
            status, _ = probes.storage([connection])
        self.assertEqual(status, "UNKNOWN")

    def test_html_escapes_report_text(self):
        report = readiness.evaluate(Path("unused"), mapping("RC-DOCKER"), {}, demo=True)
        payload = '<script>alert("fixture")</script>'
        report["checks"][0]["message"] = payload
        report["checks"][0]["title"] = payload
        with tempfile.TemporaryDirectory() as tmp:
            readiness.write_report(report, Path(tmp))
            document = (Path(tmp) / "readiness.html").read_text(encoding="utf-8")
            saved = json.loads((Path(tmp) / "readiness.json").read_text(encoding="utf-8"))
        self.assertNotIn(payload, document)
        self.assertIn("&lt;script&gt;", document)
        self.assertEqual(saved["mode"], "demo")
        self.assertIn('scope="col"', document)
        self.assertIn('tabindex="0"', document)

    def test_mapping_rejects_duplicate_checks_and_unknown_modules(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            module_dir = root / "website/data/modules"
            module_dir.mkdir(parents=True)
            (module_dir / "T1-01.json").write_text('{"id":"T1-01"}', encoding="utf-8")
            path = root / "mapping.json"
            path.write_text(json.dumps(mapping("RC-PYTHON", "RC-PYTHON")), encoding="utf-8")
            with self.assertRaises(ValueError):
                readiness.load_mapping(path, root)
            bad = mapping("RC-PYTHON")
            bad["checks"][0]["modules"] = ["T99-99"]
            path.write_text(json.dumps(bad), encoding="utf-8")
            with self.assertRaises(ValueError):
                readiness.load_mapping(path, root)

    def test_env_parser_never_expands_expressions_and_respects_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "config.env"
            path.write_text('UNEXPANDED="$(do-not-run)"\nSETTING=file\nCOMMENT=value # comment\n', encoding="utf-8")
            with patch.dict(readiness.os.environ, {"SETTING": "process"}, clear=True):
                env = readiness.read_env(path)
        self.assertEqual(env["UNEXPANDED"], "$(do-not-run)")
        self.assertEqual(env["SETTING"], "process")
        self.assertEqual(env["COMMENT"], "value")


    def test_bootstrap_selection_does_not_probe_azure(self):
        with patch.object(readiness.Probes, "login", side_effect=AssertionError("login called")) as login:
            report = readiness.evaluate(Path("unused"), mapping("RC-AZURE-LOGIN", "RC-FOUNDRY-ENDPOINT"), ENV, modules=["T0-01"])
        login.assert_not_called()
        self.assertTrue(all(c["status"] == "SKIP" for c in report["checks"]))

    def test_conflicting_tenant_variables_prevent_cloud_inspection(self):
        env = dict(ENV, AZURE_TENANT_ID=OTHER_TENANT)
        with patch.object(readiness.Probes, "command") as command:
            status, _ = readiness.Probes(env).login()
        command.assert_not_called()
        self.assertEqual(status, "FAIL")

    def test_all_automated_cloud_probes_use_only_inspection_commands(self):
        import base64
        principal = "44444444-4444-4444-4444-444444444444"
        project_mi = "55555555-5555-5555-5555-555555555555"
        payload = base64.urlsafe_b64encode(json.dumps({"oid": principal, "tid": TENANT}).encode()).decode().rstrip("=")
        fake_token = "fixture." + payload + ".not-a-real-token"
        deployment = {"name": "fixture-chat", "properties": {"provisioningState": "Succeeded", "model": {"name": "fixture-model"}}}
        connections = [
            {"properties": {"target": "https://fixturestorage.blob.core.windows.net"}},
            {"properties": {"category": "ApplicationInsights"}},
        ]
        rows = [{"principalId": p, "roleDefinitionId": "/roleDefinitions/" + r} for p in (principal, project_mi) for r in ("53ca6127-db72-4b80-b1b0-d745d6d5456d", "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd")]
        observed = []
        allowed = {
            ("account", "show"), ("account", "get-access-token"),
            ("cognitiveservices", "usage", "list"),
            ("role", "assignment", "list"), ("storage", "account", "list"),
        }
        def command(args, **kwargs):
            self.assertEqual(args[0], "fixture-az")
            self.assertIn("--subscription", args)
            self.assertEqual(args[args.index("--subscription") + 1], SUBSCRIPTION)
            operation = args[1:args.index("--subscription")]
            observed.append(operation)
            if operation[0] == "rest":
                self.assertEqual(operation[operation.index("--method") + 1], "get")
                url = operation[operation.index("--url") + 1]
                self.assertNotIn("/responses", url)
                self.assertNotIn("/chat/completions", url)
                if "/deployments?" in url:
                    return {"value": [deployment]}
                if "/connections?" in url:
                    return {"value": connections}
                if "/projects/fixture-project?" in url:
                    return {"identity": {"principalId": project_mi}}
                return {"location": "eastus2", "data": [], "value": []}
            prefix = tuple(operation[:3]) if operation[0] in {"cognitiveservices", "role", "storage"} else tuple(operation[:2])
            self.assertIn(prefix, allowed)
            if prefix == ("account", "show"):
                return {"id": SUBSCRIPTION, "tenantId": TENANT, "state": "Enabled"}
            if prefix == ("account", "get-access-token"):
                return {"accessToken": fake_token}
            if prefix == ("cognitiveservices", "usage", "list"):
                return [{"name": {"value": "OpenAI.fixture-model"}, "currentValue": 10, "limit": 100}]
            if prefix == ("role", "assignment", "list"):
                return rows
            return [{"name": "fixturestorage", "publicNetworkAccess": "Enabled", "networkRuleSet": {"defaultAction": "Allow"}}]
        probes = readiness.Probes(ENV)
        probes.az_command = ["fixture-az"]
        with patch.object(probes, "command", side_effect=command):
            self.assertEqual(probes.login()[0], "PASS")
            self.assertEqual(probes.endpoint()[0], "PASS")
            self.assertEqual(probes.models(["FOUNDRY_MODEL"], probes.deployments())[0], "PASS")
            self.assertEqual(probes.quota([deployment])[0], "PASS")
            self.assertEqual(probes.rbac()[0], "PASS")
            self.assertEqual(probes.search()[0], "PASS")
            self.assertEqual(probes.storage(probes.connections())[0], "PASS")
            self.assertEqual(probes.insights(probes.connections())[0], "PASS")
        self.assertGreaterEqual(len(observed), 12)
        self.assertFalse(any(any(arg.lower() in {"post", "put", "patch", "delete", "create", "update", "invoke"} for arg in operation) for operation in observed))



    def test_scoped_optional_resources_pass_only_observed_ready_state(self):
        cases = [
            ("RC-APIM", "APIM_SERVICE_NAME", "Microsoft.ApiManagement/service", {"properties": {"provisioningState": "Succeeded"}}),
            ("RC-FUNCTIONS", "AZURE_FUNCTION_APP_NAME", "Microsoft.Web/sites", {"kind": "functionapp,linux", "properties": {"state": "Running"}}),
            ("RC-AKS", "AKS_CLUSTER_NAME", "Microsoft.ContainerService/managedClusters", {"properties": {"provisioningState": "Succeeded", "powerState": {"code": "Running"}}}),
            ("RC-COSMOS", "COSMOS_ACCOUNT_NAME", "Microsoft.DocumentDB/databaseAccounts", {"properties": {"provisioningState": "Succeeded"}}),
            ("RC-SQL", "AZURE_SQL_SERVER", "Microsoft.Sql/servers", {"properties": {"state": "Ready"}}),
        ]
        for cid, key, provider, resource in cases:
            with self.subTest(check=cid):
                env = dict(ENV, AZURE_RESOURCE_GROUP="default-rg", **{key: "fixture-resource", key + "_RESOURCE_GROUP": "specific-rg"})
                probes = readiness.Probes(env)
                with patch.object(probes, "arm", return_value=resource) as arm:
                    status, message = readiness.optional_check(cid, env, probes)
                self.assertEqual(status, "PASS")
                target, version = arm.call_args.args
                self.assertEqual(target, f"/subscriptions/{SUBSCRIPTION}/resourceGroups/specific-rg/providers/{provider}/fixture-resource")
                self.assertRegex(version, r"^20\d\d-\d\d-\d\d$")
                self.assertNotIn(SUBSCRIPTION, message)

    def test_unready_optional_resources_never_pass(self):
        for cid, key in [("RC-APIM", "APIM_SERVICE_NAME"), ("RC-FUNCTIONS", "AZURE_FUNCTION_APP_NAME"), ("RC-AKS", "AKS_CLUSTER_NAME"), ("RC-COSMOS", "COSMOS_ACCOUNT_NAME"), ("RC-SQL", "AZURE_SQL_SERVER")]:
            for state in ("Creating", "Failed", "Stopped", None):
                with self.subTest(check=cid, state=state):
                    env = dict(ENV, AZURE_RESOURCE_GROUP="fixture-rg", **{key: "fixture-resource"})
                    probes = readiness.Probes(env)
                    with patch.object(probes, "arm", return_value={"kind": "functionapp", "properties": {"provisioningState": state}}):
                        self.assertEqual(readiness.optional_check(cid, env, probes)[0], "UNKNOWN")

    def test_stopped_function_or_cluster_overrides_successful_provisioning(self):
        cases = [
            ("RC-FUNCTIONS", "AZURE_FUNCTION_APP_NAME", {"kind": "functionapp", "properties": {"provisioningState": "Succeeded", "state": "Stopped"}}),
            ("RC-AKS", "AKS_CLUSTER_NAME", {"properties": {"provisioningState": "Succeeded", "powerState": {"code": "Stopped"}}}),
        ]
        for cid, key, resource in cases:
            with self.subTest(check=cid):
                env = dict(ENV, AZURE_RESOURCE_GROUP="fixture-rg", **{key: "fixture-resource"})
                probes = readiness.Probes(env)
                with patch.object(probes, "arm", return_value=resource):
                    self.assertEqual(readiness.optional_check(cid, env, probes)[0], "UNKNOWN")
        env = dict(ENV, AZURE_RESOURCE_GROUP="fixture-rg", AZURE_FUNCTION_APP_NAME="fixture-webapp")
        probes = readiness.Probes(env)
        with patch.object(probes, "arm", return_value={"kind": "app,linux", "properties": {"state": "Running"}}):
            self.assertNotEqual(readiness.optional_check("RC-FUNCTIONS", env, probes)[0], "PASS")

    def test_missing_or_malformed_optional_setup_does_not_read_azure(self):
        probes = readiness.Probes(ENV)
        with patch.object(probes, "arm") as arm:
            self.assertEqual(readiness.optional_check("RC-COSMOS", ENV, probes)[0], "SKIP")
            env = dict(ENV, COSMOS_ACCOUNT_NAME="https://other.example/account", AZURE_RESOURCE_GROUP="fixture-rg")
            self.assertEqual(readiness.optional_check("RC-COSMOS", env, probes)[0], "FAIL")
            env = dict(ENV, COSMOS_ACCOUNT_NAME="fixture", AZURE_RESOURCE_GROUP=f"/subscriptions/{OTHER_TENANT}/resourceGroups/other")
            self.assertEqual(readiness.optional_check("RC-COSMOS", env, probes)[0], "FAIL")
        arm.assert_not_called()

    def test_optional_resource_transport_is_scoped_get_without_mutation(self):
        for cid, key in [("RC-APIM", "APIM_SERVICE_NAME"), ("RC-FUNCTIONS", "AZURE_FUNCTION_APP_NAME"), ("RC-AKS", "AKS_CLUSTER_NAME"), ("RC-COSMOS", "COSMOS_ACCOUNT_NAME"), ("RC-SQL", "AZURE_SQL_SERVER")]:
            with self.subTest(check=cid):
                env = dict(ENV, AZURE_RESOURCE_GROUP="fixture-rg", **{key: "fixture-resource"})
                probes = readiness.Probes(env)
                probes.az_command = ["fixture-az"]
                probes.login_ok = True
                resource = {"kind": "functionapp", "properties": {"provisioningState": "Succeeded", "state": "Running", "powerState": {"code": "Running"}}}
                with patch.object(probes, "command", return_value=resource) as command:
                    self.assertEqual(readiness.optional_check(cid, env, probes)[0], "PASS")
                args = command.call_args.args[0]
                self.assertEqual(args[1:4], ["rest", "--method", "get"])
                self.assertEqual(args[args.index("--subscription") + 1], SUBSCRIPTION)
                self.assertTrue(args[args.index("--url") + 1].startswith("https://management.azure.com/subscriptions/" + SUBSCRIPTION + "/"))
                self.assertFalse(any(arg.lower() in {"post", "put", "patch", "delete", "create", "update", "invoke"} for arg in args))
                probes.login_ok = False
                with patch.object(probes, "command") as command:
                    with self.assertRaises(readiness.ProbeError):
                        readiness.optional_check(cid, env, probes)
                command.assert_not_called()

    def test_selected_report_scopes_each_checks_modules(self):
        sample = mapping("RC-PYTHON", "RC-DOCKER")
        sample["checks"][0]["modules"] = ["T1-01", "T2-01"]
        sample["checks"][1]["modules"] = ["T2-01"]
        report = readiness.evaluate(Path("unused"), sample, {}, demo=True, modules=["T1-01"])
        self.assertEqual(report["checks"][0]["modules"], ["T1-01"])
        self.assertEqual(report["checks"][0]["status"], "PASS")
        self.assertEqual(report["checks"][1]["modules"], [])
        self.assertEqual(report["checks"][1]["status"], "SKIP")


if __name__ == "__main__":
    unittest.main()
