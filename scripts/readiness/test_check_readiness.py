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
from unittest.mock import MagicMock, patch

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
    "AZURE_AI_MODEL_DEPLOYMENT_NAME": "gpt-6.1-sol",
    "FOUNDRY_MODEL": "gpt-6.1-sol",
    "AZURE_OPENAI_CHAT_DEPLOYMENT_NAME": "gpt-6.1-sol",
    "AZURE_AI_SEARCH_ENDPOINT": "https://fixture-search.search.windows.net",
}


def mapping(*ids):
    return {"schemaVersion": 1, "checks": [
        {"id": cid, "title": cid, "modules": ["T1-01"], "description": "Fixture probe", "remediation": "Fixture next step"}
        for cid in ids
    ]}


class ReadinessTests(unittest.TestCase):
    def test_router_checks_roles_read_by_the_notebook_and_retains_preview_unknown(self):
        env = dict(ENV, AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME="gpt-6.1-sol",
                   AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME="gpt-6.1-sol")
        deployment = {"name": "gpt-6.1-sol", "properties": {
            "provisioningState": "Succeeded", "model": {"name": "gpt-6.1-sol"}}}
        with patch.object(readiness.Probes, "login", return_value=("PASS", "fixture")), patch.object(
                readiness.Probes, "deployments", return_value=[deployment]):
            report = readiness.evaluate(Path("unused"), mapping("RC-MODEL-ROUTER", "RC-PREVIEW"), env)
            self.assertEqual(report["checks"][0]["status"], "PASS")
            self.assertEqual(report["checks"][1]["status"], "UNKNOWN")
            env["AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME"] = "gpt-5.4"
            report = readiness.evaluate(Path("unused"), mapping("RC-MODEL-ROUTER"), env)
            self.assertEqual(report["checks"][0]["status"], "FAIL")

    def test_module_only_requires_are_probed_before_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "website/data/modules"
            folder.mkdir(parents=True)
            path = root / "map.json"
            path.write_text(json.dumps(mapping("RC-ENV", "RC-AZURE-LOGIN")), encoding="utf-8")
            (folder / "T1-01.json").write_text(json.dumps({"id": "T1-01", "requires": ["RC-ENV"]}))
            extra = folder / "T2-08.json"
            extra.write_text(json.dumps({"id": "T2-08", "requires": ["RC-AZURE-LOGIN"]}))
            checks = readiness.load_mapping(path, root)
            self.assertEqual(checks["checks"][0]["modules"], ["T1-01"])
            self.assertEqual(checks["checks"][1]["modules"], ["T1-01", "T2-08"])
            with patch.object(readiness.Probes, "login", return_value=("FAIL", "fixture")) as login:
                report = readiness.evaluate(root, checks, ENV, modules=["T2-08"])
            login.assert_called_once()
            self.assertEqual(report["checks"][0]["status"], "SKIP")
            self.assertEqual(report["checks"][1]["modules"], ["T2-08"])
            self.assertEqual(report["checks"][1]["status"], "FAIL")
            extra.write_text(json.dumps({"id": "T2-08", "requires": ["RC-UNKNOWN"]}))
            with self.assertRaises(ValueError):
                readiness.load_mapping(path, root)

    def test_cli_failure_retries_only_the_verified_tenant_and_consumes_the_sdk_lists(self):
        identity, projects, indexes = MagicMock(), MagicMock(), MagicMock()
        sdk = {"azure.identity": identity, "azure.ai.projects": projects,
               "azure.search.documents.indexes": indexes}
        project = projects.AIProjectClient.return_value.__enter__.return_value
        search = indexes.SearchIndexClient.return_value.__enter__.return_value
        probes = readiness.Probes(ENV, timeout=47)
        with patch.dict("sys.modules", sdk), patch.object(probes, "cli", side_effect=readiness.ProbeError("403")):
            for operation in (probes.endpoint, probes.search):
                with self.assertRaises(readiness.ProbeError):
                    operation()
            identity.AzureCliCredential.assert_not_called()
            probes.login_ok = True
            for operation in (probes.endpoint, probes.search):
                status, message = operation()
                self.assertEqual(status, "PASS")
                self.assertIn("SDK", message)
                identity.AzureCliCredential.assert_called_with(tenant_id=TENANT, process_timeout=47)
            project.agents.list.assert_called_once_with(limit=1)
            search.list_index_names.assert_called_once_with()
            project.agents.list.return_value.__iter__.assert_called_once()
            search.list_index_names.return_value.__iter__.assert_called_once()
            self.assertEqual(projects.AIProjectClient.call_args.kwargs["endpoint"], ENV["FOUNDRY_PROJECT_ENDPOINT"])
            self.assertEqual(indexes.SearchIndexClient.call_args.kwargs["endpoint"], ENV["AZURE_AI_SEARCH_ENDPOINT"])
            for listing, operation in [(project.agents.list, probes.endpoint), (search.list_index_names, probes.search)]:
                listing.return_value.__iter__.side_effect = RuntimeError("PRIVATE_fixture")
                with self.assertRaises(readiness.ProbeError) as caught:
                    operation()
                self.assertNotIn("PRIVATE_fixture", str(caught.exception))

    def test_data_notebook_hosts_resolve_to_their_own_arm_resources(self):
        probes = readiness.Probes(ENV)
        env = dict(ENV, AZURE_RESOURCE_GROUP="default-rg", AZURE_SQL_SERVER="bank-sql.database.windows.net",
                   COSMOS_ENDPOINT="https://bankdata.documents.azure.com:443/", COSMOS_RESOURCE_GROUP="data-rg")
        with patch.object(probes, "arm", return_value={"properties": {"state": "Ready"}}) as arm:
            for cid, resource in [("RC-SQL", "default-rg/providers/Microsoft.Sql/servers/bank-sql"),
                                  ("RC-COSMOS", "data-rg/providers/Microsoft.DocumentDB/databaseAccounts/bankdata")]:
                self.assertEqual(readiness.optional_check(cid, env, probes)[0], "PASS")
                self.assertEqual(arm.call_args.args[0], f"/subscriptions/{SUBSCRIPTION}/resourceGroups/{resource}")
        with patch.object(probes, "arm") as arm:
            for cid, bad in [("RC-SQL", {"AZURE_SQL_SERVER": "bank.database.windows.net.other.test"}),
                             ("RC-COSMOS", {"COSMOS_ACCOUNT_NAME": "different"}),
                             ("RC-COSMOS", {"COSMOS_ENDPOINT": "https://bank.documents.azure.com/other"})]:
                self.assertEqual(readiness.optional_check(cid, dict(env, **bad), probes)[0], "FAIL")
            arm.assert_not_called()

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
        deployment = {"name": "gpt-6.1-sol", "properties": {"provisioningState": "Succeeded", "model": {"name": "gpt-6.1-sol"}}}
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
                return [{"name": {"value": "OpenAI.gpt-6.1-sol"}, "currentValue": 10, "limit": 100}]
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


class ModelPolicyTests(unittest.TestCase):
    @staticmethod
    def deployment(name="gpt-6.1-sol", actual=None, state="Succeeded"):
        return {"name": name, "properties": {"provisioningState": state, "model": {"name": actual or name}}}

    def test_gpt_floor_uses_numeric_versions_and_rejects_routers(self):
        for name in ("gpt-6.1-sol", "gpt-6.10-sol", "gpt-7", "gpt-7-sol"):
            with self.subTest(name=name):
                self.assertTrue(readiness.permitted_model_name(name, "gpt"))
        for name in ("gpt-4.1", "gpt-5.4", "gpt-6-sol", "gpt-6.0-astra", "model-router", "gpt-6.1-", "gpt-6.1 sol", "GPT-6.1-sol", "claude-sonnet-5-5"):
            with self.subTest(name=name):
                self.assertFalse(readiness.permitted_model_name(name, "gpt"))

    def test_claude_floor_future_versions_and_protected_names(self):
        for name in ("claude-sonnet-5-5", "claude-haiku-5-5", "claude-sonnet-5.6", "claude-sonnet-6", "claude-opus-6-1"):
            with self.subTest(name=name):
                self.assertTrue(readiness.permitted_model_name(name, "claude"))
        for name in ("claude-sonnet-5", "claude-sonnet-5-20260101", "claude-sonnet-5-4", "claude-fable-5-5", "claude-sonnet-5-5-other", "claude-opus-5-5", "claude-opus-5-5-dz", "claude-opus-5"):
            with self.subTest(name=name):
                self.assertFalse(readiness.permitted_model_name(name, "claude"))

    def test_arm_model_policy_rejects_old_names_aliases_and_router(self):
        for name, actual in (("gpt-5.4", "gpt-5.4"), ("gpt-6.1-sol", "gpt-5.4"),
                             ("gpt-6.1-sol-alias", "gpt-6.1-sol"), ("model-router", "model-router"),
                             ("claude-opus-5-5", "claude-opus-5-5")):
            with self.subTest(deployment=name, model=actual):
                probes = readiness.Probes(dict(ENV, FOUNDRY_MODEL=name))
                self.assertEqual(probes.models(["FOUNDRY_MODEL"], [self.deployment(name, actual)])[0], "FAIL")

    def test_missing_metadata_and_unprovisioned_deployment_cannot_pass(self):
        probes = readiness.Probes(ENV)
        for row in ({"name": "gpt-6.1-sol", "properties": {"provisioningState": "Succeeded"}},
                    self.deployment(state="Creating")):
            with self.subTest(row=row):
                self.assertEqual(probes.models(["FOUNDRY_MODEL"], [row])[0], "UNKNOWN")
        self.assertEqual(probes.models(["FOUNDRY_MODEL"], [])[0], "FAIL")
        self.assertEqual(probes.models(["FOUNDRY_MODEL"], [self.deployment()])[0], "PASS")
        future = readiness.Probes(dict(ENV, FOUNDRY_MODEL="gpt-7-sol"))
        self.assertEqual(future.models(["FOUNDRY_MODEL"], [self.deployment("gpt-7-sol")])[0], "PASS")

    def test_embedding_policy_is_not_the_chat_policy(self):
        probes = readiness.Probes(dict(ENV, EMBEDDING_MODEL_DEPLOYMENT_NAME="text-embedding-3-large"))
        rows = [self.deployment("text-embedding-3-large")]
        self.assertEqual(probes.models(["EMBEDDING_MODEL_DEPLOYMENT_NAME"], rows, family="embedding")[0], "PASS")
        self.assertEqual(probes.models(["EMBEDDING_MODEL_DEPLOYMENT_NAME"], rows)[0], "FAIL")
        old = readiness.Probes(dict(ENV, EMBEDDING_MODEL_DEPLOYMENT_NAME="text-embedding-ada-002"))
        self.assertEqual(old.models(["EMBEDDING_MODEL_DEPLOYMENT_NAME"], [self.deployment("text-embedding-ada-002")], family="embedding")[0], "FAIL")

    def test_three_baseline_roles_required_and_extra_roles_checked(self):
        self.assertEqual(readiness.model_environment_error(ENV), "")
        for key in readiness.GPT_REQUIRED_KEYS:
            with self.subTest(key=key):
                env = dict(ENV)
                env.pop(key)
                self.assertIn(key, readiness.model_environment_error(env))
        for key in (*readiness.GPT_ROLE_KEYS, *readiness.GPT_ROUTER_KEYS):
            with self.subTest(key=key):
                self.assertIn(key, readiness.model_environment_error(dict(ENV, **{key: "gpt-5.4"})))
        env = dict(ENV, AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME="gpt-6.1-sol", AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME="gpt-7-sol")
        self.assertEqual(set(readiness.primary_model_keys(env)), set(readiness.GPT_ROLE_KEYS))
        with patch.object(readiness.Probes, "login", return_value=("PASS", "fixture")), patch.object(readiness.Probes, "deployments", return_value=[self.deployment()]):
            report = readiness.evaluate(Path("unused"), mapping("RC-MODEL-CHAT"), env)
        self.assertEqual(report["checks"][0]["status"], "FAIL", "Unverified configured agentic role must be checked too")

    def test_claude_needs_its_explicit_endpoint_and_matching_family(self):
        env = dict(ENV, CLAUDE_MODEL_DEPLOYMENT_NAME="claude-sonnet-5-5")
        self.assertIn("CLAUDE_PROJECT_ENDPOINT", readiness.model_environment_error(env))
        env["CLAUDE_PROJECT_ENDPOINT"] = "https://claude-fixture.services.ai.azure.com/api/projects/claude-project"
        self.assertEqual(readiness.model_environment_error(env), "")
        env["CLAUDE_FAST_MODEL_DEPLOYMENT_NAME"] = "claude-sonnet-5"
        self.assertIn("CLAUDE_FAST_MODEL_DEPLOYMENT_NAME", readiness.model_environment_error(env))
        env["CLAUDE_FAST_MODEL_DEPLOYMENT_NAME"] = "gpt-6.1-sol"
        self.assertIn("CLAUDE_FAST_MODEL_DEPLOYMENT_NAME", readiness.model_environment_error(env))

    def test_model_context_binds_only_named_roles_and_routes(self):
        original = readiness.model_policy_context(ENV)
        self.assertEqual(original["version"], readiness.MODEL_POLICY_VERSION)
        self.assertRegex(original["configSha256"], r"^[a-f0-9]{64}$")
        for key in ("FOUNDRY_MODEL", "CLAUDE_MODEL_DEPLOYMENT_NAME", "CLAUDE_PROJECT_ENDPOINT", "PROJECT_RESOURCE_ID"):
            self.assertNotEqual(readiness.model_policy_context(dict(ENV, **{key: "changed"})), original)
        secret_env = dict(ENV, AZURE_OPENAI_API_KEY="SECRET_fixture", AZURE_CLIENT_SECRET="SECRET_fixture", APPLICATIONINSIGHTS_CONNECTION_STRING="SECRET_fixture")
        self.assertEqual(readiness.model_policy_context(secret_env), original)
        receipt = json.dumps(original)
        self.assertNotIn(SUBSCRIPTION, receipt)
        self.assertNotIn("fixture-account", receipt)
        self.assertNotIn("SECRET_fixture", receipt)

    def test_only_model_related_live_checks_carry_policy_evidence(self):
        report = readiness.evaluate(Path("unused"), mapping("RC-ENV", "RC-PREVIEW"), ENV, offline=True)
        self.assertEqual(report["checks"][0]["status"], "PASS")
        self.assertEqual(report["checks"][0]["modelPolicy"], readiness.model_policy_context(ENV))
        self.assertNotIn("modelPolicy", report["checks"][1])
        demo = readiness.evaluate(Path("unused"), mapping("RC-ENV"), {}, demo=True)
        self.assertNotIn("modelPolicy", demo["checks"][0])


if __name__ == "__main__":
    unittest.main()
