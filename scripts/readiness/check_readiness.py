#!/usr/bin/env python3
"""Read-only workshop prerequisites. No credentials or resource identifiers in reports."""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import html
import hashlib
from importlib import metadata
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
GUID = re.compile(r"^[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}$")
PROJECT_ID = re.compile(r"^/subscriptions/([^/]+)/resourceGroups/([^/]+)/providers/Microsoft.CognitiveServices/accounts/([^/]+)/projects/([^/]+)$", re.I)
FOUNDRY_ENDPOINT = re.compile(r"^https://([a-z0-9-]+)\.services\.ai\.azure\.com/api/projects/([a-zA-Z0-9_-]+)/?$", re.I)
STATUSES = {"PASS", "FAIL", "UNKNOWN", "SKIP"}


# Bump when model evidence requirements change: old reports cannot certify a
# newer policy. Values in the digest are limited to model names and routing.
MODEL_POLICY_VERSION = "gpt61-claude55-v1"
MODEL_POLICY_CHECKS = frozenset({"RC-ENV", "RC-MODEL-CHAT", "RC-MODEL-ROUTER", "RC-MODEL-EMBEDDING"})
GPT_REQUIRED_KEYS = ("AZURE_AI_MODEL_DEPLOYMENT_NAME", "FOUNDRY_MODEL", "AZURE_OPENAI_CHAT_DEPLOYMENT_NAME")
GPT_ROLE_KEYS = (*GPT_REQUIRED_KEYS, "AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME", "AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME")
GPT_ROUTER_KEYS = ("MODEL_DEPLOYMENT_NAME_MINI", "MODEL_DEPLOYMENT_NAME_NANO")
CLAUDE_ROLE_KEYS = ("CLAUDE_MODEL_DEPLOYMENT_NAME", "CLAUDE_PREMIUM_MODEL_DEPLOYMENT_NAME", "CLAUDE_FAST_MODEL_DEPLOYMENT_NAME", "BAKEOFF_PARTNER_DEPLOYMENT")
PROTECTED_DEPLOYMENTS = frozenset({"claude-opus-5-5", "claude-opus-5-5-dz", "claude-opus-5"})
MODEL_CONFIG_KEYS = (*GPT_ROLE_KEYS, *GPT_ROUTER_KEYS, *CLAUDE_ROLE_KEYS,
                     "EMBEDDING_MODEL_DEPLOYMENT_NAME", "FOUNDRY_PROJECT_ENDPOINT", "AZURE_OPENAI_ENDPOINT",
                     "CLAUDE_PROJECT_ENDPOINT", "PROJECT_RESOURCE_ID", "AZURE_SUBSCRIPTION_ID", "AZURE_TENANT_ID", "TENANT_ID")


def permitted_model_name(name, family):
    """Parse actual model family/version; a friendly deployment alias is not proof."""
    if not isinstance(name, str) or name in PROTECTED_DEPLOYMENTS:
        return False
    if family == "gpt":
        match = re.fullmatch(r"gpt-(\d+)(?:\.(\d+))?(?:-[a-z0-9]+(?:[.-][a-z0-9]+)*)?", name)
        return bool(match and (int(match[1]), int(match[2] or 0)) >= (6, 1))
    if family == "claude":
        match = re.fullmatch(r"claude-(?:sonnet|haiku|opus)-(\d+)(?:[-.](\d{1,2}))?(?:-\d{8})?", name)
        return bool(match and (int(match[1]), int(match[2] or 0)) >= (5, 5))
    if family == "embedding":
        # Embedding generations are independent of the GPT/Claude chat floor.
        match = re.fullmatch(r"text-embedding-(\d+)-(?:small|large)", name)
        return bool(match and int(match[1]) >= 3)
    return False


def primary_model_keys(env):
    return [*GPT_REQUIRED_KEYS, *(key for key in GPT_ROLE_KEYS[len(GPT_REQUIRED_KEYS):] if env.get(key))]


def model_environment_error(env):
    """Return only a fixed explanation and key names; never configuration values."""
    missing = [key for key in GPT_REQUIRED_KEYS if not configured(env.get(key))]
    if missing:
        return "Configure the required GPT deployment settings: " + ", ".join(missing) + "."
    for family, keys in (("gpt", (*GPT_ROLE_KEYS, *GPT_ROUTER_KEYS)), ("claude", CLAUDE_ROLE_KEYS)):
        for key in keys:
            if env.get(key) and not permitted_model_name(env[key], family):
                return "Model policy rejects " + key + ": use GPT 6.1+ or Claude 5.5+ in its matching role; protected proxy deployments and model-router are not workshop roles."
    if any(env.get(key) for key in CLAUDE_ROLE_KEYS):
        endpoint = env.get("CLAUDE_PROJECT_ENDPOINT", "")
        if not configured(endpoint) or not FOUNDRY_ENDPOINT.fullmatch(endpoint):
            return "Configure an explicit HTTPS CLAUDE_PROJECT_ENDPOINT for Claude roles; the GPT project endpoint is not a fallback."
    embedding = env.get("EMBEDDING_MODEL_DEPLOYMENT_NAME")
    if embedding and not permitted_model_name(embedding, "embedding"):
        return "EMBEDDING_MODEL_DEPLOYMENT_NAME must name a current text-embedding deployment, separately from chat roles."
    return ""


def model_policy_context(env):
    """Bind model evidence to its version and exact role/project configuration.

    The allowlist deliberately excludes credentials, tokens and connection
    strings. Reports contain only the digest, never its configuration inputs.
    """
    values = {key: env.get(key, "") for key in MODEL_CONFIG_KEYS}
    digest = hashlib.sha256(json.dumps(values, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    return {"version": MODEL_POLICY_VERSION, "configSha256": digest}


def configured(value):
    return bool(value and not re.search(r"<|>|your[-_ ]|placeholder|changeme", value, re.I))


def read_env(path):
    """Parse assignments without interpolation or executing shell expressions."""
    values = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            match = re.match(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", line)
            if not match:
                continue
            key, value = match.groups()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            else:
                value = value.split(" #", 1)[0].strip()
            values[key] = value
    values.update(os.environ)  # Same precedence as load_dotenv(override=False).
    return values


class ProbeError(Exception):
    """Only fixed, non-sensitive messages cross this boundary."""


class Probes:
    def __init__(self, env, timeout=90, offline=False):
        self.env, self.timeout, self.offline = env, timeout, offline
        self.subscription = env.get("AZURE_SUBSCRIPTION_ID", "")
        self.tenant = env.get("AZURE_TENANT_ID") or env.get("TENANT_ID", "")
        self.project_match = PROJECT_ID.fullmatch(env.get("PROJECT_RESOURCE_ID", ""))
        self.account_id = env.get("PROJECT_RESOURCE_ID", "").rsplit("/projects/", 1)[0]
        self.az = shutil.which("az")
        self.az_command = [self.az] if self.az else []
        # Windows' az.cmd passes arguments through cmd.exe. Use the bundled Python
        # directly so URLs, spaces and dotenv values are never shell-interpreted.
        if self.az and os.name == "nt":
            bundled = Path(self.az).resolve().parent.parent / "python.exe"
            if bundled.is_file():
                self.az_command = [str(bundled), "-m", "azure.cli"]
            else:
                self.az_command = []
        self.login_ok = False

    def command(self, args, *, as_json=True):
        try:
            result = subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                                    errors="replace", timeout=self.timeout, check=False)
        except subprocess.TimeoutExpired:
            raise ProbeError("Read-only probe timed out; retry after checking CLI availability.") from None
        except OSError:
            raise ProbeError("Required command is unavailable.") from None
        if result.returncode:
            # Never expose stderr: CLIs often include endpoints, IDs and token fragments.
            raise ProbeError("Read-only probe failed; check sign-in, permissions, networking and tool installation locally.")
        try:
            return json.loads(result.stdout) if as_json else result.stdout.strip()
        except (ValueError, TypeError):
            raise ProbeError("Read-only probe returned an unexpected response.") from None

    def cli(self, *args):
        if self.offline:
            raise ProbeError("Offline mode: this service prerequisite was not checked.")
        if not self.az_command:
            raise ProbeError("Azure CLI is missing; install it and sign in to the intended tenant.")
        if not GUID.fullmatch(self.subscription) or not GUID.fullmatch(self.tenant):
            raise ProbeError("Set valid tenant and subscription settings before cloud checks.")
        return self.command([*self.az_command, *args, "--subscription", self.subscription, "--only-show-errors", "-o", "json"])

    def arm(self, resource_id, api_version="2025-04-01-preview"):
        if not self.login_ok:
            raise ProbeError("Cloud checks require a verified sign-in and matching project configuration.")
        if not resource_id.lower().startswith("/subscriptions/" + self.subscription.lower() + "/") or "?" in resource_id or "#" in resource_id:
            raise ProbeError("Resource configuration is outside the selected subscription or malformed.")
        return self.cli("rest", "--method", "get", "--url", "https://management.azure.com" + resource_id + "?api-version=" + api_version)

    def login(self):
        if self.env.get("AZURE_TENANT_ID") and self.env.get("TENANT_ID") and self.env["AZURE_TENANT_ID"].lower() != self.env["TENANT_ID"].lower():
            return "FAIL", "TENANT_ID and AZURE_TENANT_ID disagree; resolve the configuration before cloud checks."
        if not self.project_match or self.project_match[1].lower() != self.subscription.lower():
            return "FAIL", "PROJECT_RESOURCE_ID must identify a project in the configured subscription."
        endpoint = FOUNDRY_ENDPOINT.fullmatch(self.env.get("FOUNDRY_PROJECT_ENDPOINT", ""))
        if not endpoint or endpoint[1].lower() != self.project_match[3].lower() or endpoint[2] != self.project_match[4]:
            return "FAIL", "Project endpoint and ARM project configuration must identify the same project."
        account = self.cli("account", "show")
        if account.get("id", "").lower() != self.subscription.lower() or account.get("tenantId", "").lower() != self.tenant.lower() or account.get("state") != "Enabled":
            return "FAIL", "Azure CLI identity does not match the configured enabled subscription and tenant."
        self.login_ok = True
        return "PASS", "Azure CLI can access the configured enabled subscription in the expected tenant."

    def _sdk_list(self, service):
        """Retry a failed CLI list with the verified tenant, without changing CLI defaults."""
        if self.offline or not self.login_ok:
            raise ProbeError("Cloud inspection requires a verified sign-in.")
        try:
            from azure.identity import AzureCliCredential

            options = dict(retry_total=0, connection_timeout=self.timeout, read_timeout=self.timeout)
            with AzureCliCredential(tenant_id=self.tenant, process_timeout=self.timeout) as credential:
                if service == "foundry":
                    from azure.ai.projects import AIProjectClient

                    endpoint = self.env["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
                    with AIProjectClient(endpoint=endpoint, credential=credential, **options) as client:
                        # Both lists are lazy. An empty first page is also a successful read.
                        next(iter(client.agents.list(limit=1)), None)
                elif service == "search":
                    from azure.search.documents.indexes import SearchIndexClient

                    endpoint = self.env["AZURE_AI_SEARCH_ENDPOINT"].rstrip("/")
                    with SearchIndexClient(endpoint=endpoint, credential=credential, **options) as client:
                        next(iter(client.list_index_names()), None)
                else:
                    raise ValueError("Unknown inspection service")
        except Exception:
            raise ProbeError("CLI and tenant-scoped SDK inspection failed. Check sign-in, access and connectivity.") from None

    def endpoint(self):
        if not self.login_ok:
            raise ProbeError("Sign-in or project configuration was not verified.")
        # Fixed Azure audience and strict hostname/path validation before attaching credentials.
        endpoint = self.env["FOUNDRY_PROJECT_ENDPOINT"].rstrip("/")
        try:
            self.cli("rest", "--method", "get", "--url", endpoint + "/agents?api-version=v1&limit=1", "--resource", "https://ai.azure.com")
        except ProbeError:
            self._sdk_list("foundry")
            return "PASS", "Tenant-scoped SDK agent listing succeeded after the CLI probe failed. No model invocation was made."
        return "PASS", "Authenticated Foundry agent listing succeeded. No agent or model invocation was made."

    def deployments(self):
        return self.arm(self.account_id + "/deployments").get("value", [])

    def models(self, keys, deployments, family="gpt"):
        names = [self.env.get(key, "") for key in keys]
        if not all(configured(name) for name in names):
            return "FAIL", "Configure the required deployment settings: " + ", ".join(keys) + "."
        if not all(permitted_model_name(name, family) for name in names):
            return "FAIL", "A configured deployment violates the model family/version policy; protected proxy deployments and unrestricted routers are not allowed."
        by_name = {d.get("name"): d for d in deployments}
        if not all(name in by_name for name in names):
            return "FAIL", "At least one configured deployment is absent from the selected Foundry account."
        for name in names:
            properties = by_name[name].get("properties", {})
            actual = properties.get("model", {}).get("name")
            if not actual:
                return "UNKNOWN", "The deployment's underlying model metadata is missing; its family/version could not be verified."
            if name != actual or not permitted_model_name(actual, family):
                return "FAIL", "Deployment names must equal their underlying model names and satisfy the matching family/version policy."
            if properties.get("provisioningState") != "Succeeded":
                return "UNKNOWN", "A configured deployment has not reported successful provisioning."
        return "PASS", "Deployment and underlying model names match the family/version policy and provisioning succeeded; inference was not tested."

    def quota(self, deployments):
        account = self.arm(self.account_id)
        location = account.get("location")
        if not location or not re.fullmatch(r"[a-z0-9]+", location):
            return "UNKNOWN", "Account region could not be established."
        expected = self.env.get("AZURE_LOCATION") or self.env.get("AZURE_REGION")
        if expected and expected.lower().replace(" ", "") != location.lower():
            return "FAIL", "The configured expected region differs from the Foundry account region."
        usage = self.cli("cognitiveservices", "usage", "list", "--location", location)
        selected = {self.env.get(k) for k in (*GPT_ROLE_KEYS, *GPT_ROUTER_KEYS, "EMBEDDING_MODEL_DEPLOYMENT_NAME")}
        needed = {d.get("properties", {}).get("model", {}).get("name", "").lower() for d in deployments if d.get("name") in selected} - {""}
        matched = [u for u in usage if any(m in str(u.get("name", {}).get("value", "")).lower() for m in needed)]
        if not needed or len({m for m in needed if any(m in str(u.get("name", {}).get("value", "")).lower() for u in matched)}) != len(needed):
            return "UNKNOWN", "Account region was inspected; model-specific quota rows could not all be matched."
        # Quota APIs report allocated capacity, not remaining request-rate capacity.
        if any(u.get("currentValue", 0) > u.get("limit", 0) for u in matched):
            return "FAIL", "A matching regional model quota is over its reported limit."
        return "PASS", "Region and allocated model quotas were inspected and are within limits; request-rate headroom is not measured."

    def rbac(self):
        if not self.login_ok:
            raise ProbeError("RBAC inspection requires verified sign-in.")
        token = self.cli("account", "get-access-token", "--resource", "https://management.azure.com/")
        try:
            encoded = token["accessToken"].split(".")[1]
            claims = json.loads(base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4)))
            principal = claims["oid"]
            if not GUID.fullmatch(principal) or claims.get("tid", "").lower() != self.tenant.lower():
                raise ValueError()
        except (ValueError, KeyError, IndexError):
            raise ProbeError("The CLI token identity could not be matched to the selected tenant.") from None
        finally:
            token = None
        project = self.arm(self.env["PROJECT_RESOURCE_ID"])
        project_mi = project.get("identity", {}).get("principalId")
        assignments = self.cli("role", "assignment", "list", "--scope", self.account_id, "--include-inherited", "--fill-principal-name", "false")
        foundry_user = "53ca6127-db72-4b80-b1b0-d745d6d5456d"
        openai_user = "5e0bd9bd-7b93-4f28-af87-19fc36ad61bd"
        roles = lambda identity: {a.get("roleDefinitionId", "").rsplit("/", 1)[-1].lower() for a in assignments if a.get("principalId", "").lower() == str(identity).lower() and not a.get("condition")}
        if not project_mi or not {foundry_user, openai_user} <= roles(principal) or not {foundry_user, openai_user} <= roles(project_mi):
            return "UNKNOWN", "Expected direct or inherited built-in Foundry/OpenAI grants were not all visible for the caller and project identity. Group/custom/conditional roles need separate verification."
        return "PASS", "Expected Foundry/OpenAI role assignments are visible for caller and project identity. This does not prove Search/storage permissions or evaluation-worker access."

    def search(self):
        endpoint = self.env.get("AZURE_AI_SEARCH_ENDPOINT", "").rstrip("/")
        if not re.fullmatch(r"https://[a-z0-9-]+\.search\.windows\.net", endpoint, re.I):
            return "FAIL", "Configure an HTTPS Azure AI Search endpoint."
        if not self.login_ok:
            raise ProbeError("Search data-plane inspection requires verified sign-in.")
        try:
            self.cli("rest", "--method", "get", "--url", endpoint + "/indexes?api-version=2024-07-01&$select=name", "--resource", "https://search.azure.com")
        except ProbeError:
            self._sdk_list("search")
            return "PASS", "Tenant-scoped SDK index listing succeeded after the CLI probe failed. No index writes were tested."
        return "PASS", "Authenticated Search index listing succeeded; index creation and vectorizer identities were not tested."

    def connections(self):
        rows = []
        for scope in (self.account_id, self.env["PROJECT_RESOURCE_ID"]):
            rows.extend(self.arm(scope + "/connections").get("value", []))
        return rows

    def storage(self, connections):
        names = set()
        for c in connections:
            props = c.get("properties", {})
            target = props.get("target", "")
            host = urlsplit(target if "://" in target else "https://" + target).hostname or ""
            if host.endswith(".blob.core.windows.net"):
                names.add(host.split(".")[0])
        explicit = self.env.get("AZURE_STORAGE_ACCOUNT_NAME")
        if configured(explicit):
            names.add(explicit)
        if not names:
            return "UNKNOWN", "No connected storage account could be identified. Set AZURE_STORAGE_ACCOUNT_NAME if the project connection is not visible."
        accounts = self.cli("storage", "account", "list", "--resource-group", self.project_match[2])
        matched = [a for a in accounts if a.get("name") in names]
        if len(matched) != len(names):
            return "UNKNOWN", "Some connected storage accounts were not visible in the selected resource group."
        if any(a.get("publicNetworkAccess") != "Enabled" or a.get("networkRuleSet", {}).get("defaultAction") != "Allow" for a in matched):
            return "UNKNOWN", "Connected storage restricts public access. Trusted-service/resource rules and private endpoints do not prove the managed evaluation worker can reach storage. Verify a permitted live evaluation separately; do not change shared networking."
        return "PASS", "Connected storage network configuration permits public ingress. Entra grants and managed-worker access still require separate verification."

    def insights(self, connections):
        for c in connections:
            props = c.get("properties", {})
            if "applicationinsights" in str(props.get("category", "")).lower():
                return "PASS", "An Application Insights connection exists; telemetry ingestion/query permissions were not tested."
        if configured(self.env.get("APPLICATIONINSIGHTS_CONNECTION_STRING")):
            return "UNKNOWN", "An Application Insights setting is present, but its destination and ingestion have not been verified."
        return "FAIL", "No Application Insights connection or configured destination was found."


def pin_check(root):
    try:
        from packaging.markers import Marker
    except ImportError:
        return "FAIL", "Install the hash-pinned requirements in the Python 3.13 virtual environment."
    missing, mismatched, checked = 0, 0, 0
    for line in (root / "requirements.txt").read_text(encoding="utf-8-sig").splitlines():
        line = line.strip().rstrip("\\").strip()
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)==([^\s;]+)(?:\s*;\s*(.+))?", line)
        if not match:
            continue
        package, version, marker = match.groups()
        if marker and not Marker(marker).evaluate():
            continue
        checked += 1
        try:
            mismatched += metadata.version(package) != version
        except metadata.PackageNotFoundError:
            missing += 1
    if not checked:
        return "FAIL", "No exact package pins were found in requirements.txt."
    if missing or mismatched:
        return "FAIL", f"Checked {checked} applicable lock pins: {missing} missing and {mismatched} mismatched. Reinstall with --require-hashes."
    return "PASS", f"All {checked} applicable installed package versions match the lock; installed file integrity was not measured."


def optional_check(check_id, env, probes):
    if probes.offline:
        return "UNKNOWN", "Offline mode: optional service/tool connectivity was not checked."
    if check_id == "RC-DOCKER":
        docker = shutil.which("docker")
        if not docker:
            return "SKIP", "Docker is not installed; Docker-dependent electives are unavailable."
        probes.command([docker, "version", "--format", "{{.Server.Version}}"], as_json=False)
        return "PASS", "Docker engine responded; no image was pulled or container started."
    if check_id == "RC-REDIS":
        url = env.get("REDIS_URL") or env.get("REDIS_CONNECTION_STRING")
        if not configured(url):
            return "SKIP", "Set REDIS_URL for a workshop Redis endpoint; no default server is assumed."
        if urlsplit(url).scheme not in {"redis", "rediss"}:
            return "FAIL", "REDIS_URL must use redis:// or rediss://."
        try:
            from redis import Redis
            with Redis.from_url(url, socket_timeout=min(10, probes.timeout), socket_connect_timeout=min(10, probes.timeout)) as client:
                if not client.ping():
                    raise ProbeError("Redis PING did not succeed.")
        except ImportError:
            return "FAIL", "The Redis Python package is not installed."
        return "PASS", "Authenticated Redis PING succeeded; no keys were written."
    resource_probes = {
        "RC-APIM": ("APIM_SERVICE_NAME", "Microsoft.ApiManagement/service", "2024-05-01"),
        "RC-FUNCTIONS": ("AZURE_FUNCTION_APP_NAME", "Microsoft.Web/sites", "2023-12-01"),
        "RC-AKS": ("AKS_CLUSTER_NAME", "Microsoft.ContainerService/managedClusters", "2024-10-01"),
        "RC-COSMOS": ("COSMOS_ACCOUNT_NAME", "Microsoft.DocumentDB/databaseAccounts", "2024-11-15"),
        "RC-SQL": ("AZURE_SQL_SERVER", "Microsoft.Sql/servers", "2023-08-01"),
    }
    if check_id in resource_probes:
        key, provider_type, api_version = resource_probes[check_id]
        name = env.get(key, "")
        group = env.get(key + "_RESOURCE_GROUP") or env.get("AZURE_RESOURCE_GROUP", "")
        # The data notebooks use service hostnames. ARM needs the short resource name.
        if check_id == "RC-SQL" and "." in name:
            server = re.fullmatch(r"([a-z0-9-]+)\.database\.windows\.net", name, re.I)
            if not server:
                return "FAIL", "Set AZURE_SQL_SERVER to the server name or its database.windows.net hostname."
            name = server[1]
        if check_id == "RC-COSMOS":
            group = env.get(key + "_RESOURCE_GROUP") or env.get("COSMOS_RESOURCE_GROUP") or group
            endpoint = env.get("COSMOS_ENDPOINT", "")
            if configured(endpoint):
                account = re.fullmatch(r"https://([a-z0-9-]+)\.documents\.azure\.com(?::443)?/?", endpoint, re.I)
                if not account or (configured(name) and name.lower() != account[1].lower()):
                    return "FAIL", "Set a valid COSMOS_ENDPOINT that matches the optional account name."
                name = account[1]
        if not configured(name) or not configured(group):
            return "SKIP", "Optional resource setup is missing: " + key + " and its resource group."
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.()-]*", name) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.()-]*", group):
            return "FAIL", "Optional resource name or resource group is malformed; use ARM resource names rather than URLs."
        target = "/subscriptions/" + probes.subscription + "/resourceGroups/" + group + "/providers/" + provider_type + "/" + name
        resource = probes.arm(target, api_version)
        properties = resource.get("properties", {})
        if check_id == "RC-FUNCTIONS" and "functionapp" not in resource.get("kind", "").lower().split(","):
            return "FAIL", "The configured site is not an Azure Function App."
        if check_id == "RC-FUNCTIONS" and properties.get("state") != "Running":
            return "UNKNOWN", "The Function App is not confirmed running."
        if check_id == "RC-AKS" and properties.get("powerState", {}).get("code") != "Running":
            return "UNKNOWN", "The AKS cluster is not confirmed running."
        state = properties.get("provisioningState") or properties.get("state") or properties.get("status")
        if state not in {"Succeeded", "Running", "Ready", "Online"}:
            return "UNKNOWN", "Optional resource was inspected but did not report a ready provisioning or running state."
        return "PASS", "Optional resource exists and reports a ready state in the selected subscription. Data-plane permissions, product features and module-specific configuration remain untested."
    keys = {
        "RC-APIM": ["APIM_SERVICE_NAME"], "RC-FABRIC": ["FABRIC_WORKSPACE_ID"],
        "RC-M365-CONSENT": ["M365_TENANT_ID"], "RC-SQL": ["AZURE_SQL_SERVER"],
        "RC-HORIZONDB": ["HORIZONDB_ENDPOINT"], "RC-COSMOS": ["COSMOS_ENDPOINT"],
        "RC-CONTENT-UNDERSTANDING": ["AZURE_CONTENT_UNDERSTANDING_ENDPOINT"],
        "RC-GITHUB-COPILOT": [], "RC-LOCAL-MODEL": [], "RC-AKS": ["AKS_CLUSTER_NAME"],
        "RC-FUNCTIONS": ["AZURE_FUNCTION_APP_NAME"], "RC-SPEECH": ["AZURE_SPEECH_ENDPOINT"],
        "RC-COMPUTER-USE": [], "RC-BROWSER": [], "RC-ENTRA-AGENT": [], "RC-RFT": [],
    }
    required = keys.get(check_id)
    if required is None:
        return "UNKNOWN", "No automated probe implements this prerequisite."
    if required and not all(configured(env.get(k)) for k in required):
        return "SKIP", "Optional setup is missing: " + ", ".join(required) + ". Verify the module's Before you start instructions."
    return "UNKNOWN", "This elective needs feature, licence, consent or environment verification in its module. Configuration alone is not proof; do not run it from this report."


def load_mapping(path, root):
    mapping = json.loads(path.read_text(encoding="utf-8"))
    if mapping.get("schemaVersion") != 1 or not isinstance(mapping.get("checks"), list):
        raise ValueError("Unsupported readiness mapping schema.")
    modules = [json.loads(p.read_text(encoding="utf-8")) for p in (root / "website/data/modules").glob("*.json")]
    module_ids = {module["id"] for module in modules}
    seen = set()
    for check in mapping["checks"]:
        cid = check.get("id", "")
        if not re.fullmatch(r"RC-[A-Z0-9-]+", cid) or cid in seen or not isinstance(check.get("modules"), list) or not set(check["modules"]) <= module_ids:
            raise ValueError("Readiness mapping contains an invalid/duplicate check or unknown module.")
        seen.add(cid)
    # Match validation_runner.load_catalog. A module can add a prerequisite
    # without editing the central mapping. Include it before selecting probes.
    by_id = {check["id"]: check for check in mapping["checks"]}
    for module in modules:
        required = module.get("requires", [])
        if not isinstance(required, list) or not all(isinstance(cid, str) and cid in by_id for cid in required):
            raise ValueError("Module contains invalid or unknown readiness checks.")
        for cid in required:
            scope = by_id[cid]["modules"]
            if module["id"] not in scope:
                scope.append(module["id"])
    for check in mapping["checks"]:
        check["modules"].sort()
    return mapping


def evaluate(root, mapping, env, *, demo=False, offline=False, timeout=90, modules=None):
    probes = Probes(env, timeout, offline)
    cache = {}
    def get(key, operation):
        if key not in cache:
            try:
                cache[key] = operation()
            except Exception:
                cache[key] = ProbeError("Read-only cloud inventory could not be inspected; check identity, permissions and network access locally.")
        if isinstance(cache[key], Exception):
            raise cache[key]
        return cache[key]
    required = ["TENANT_ID", "AZURE_SUBSCRIPTION_ID", "PROJECT_RESOURCE_ID", "FOUNDRY_PROJECT_ENDPOINT", "AZURE_AI_MODEL_DEPLOYMENT_NAME"]
    def environment():
        missing = [k for k in required if not configured(env.get(k) or (env.get("AZURE_TENANT_ID") if k == "TENANT_ID" else None))]
        if missing:
            return "FAIL", "Missing configuration: " + ", ".join(missing) + "."
        if any(configured(env.get(k)) for k in ("AZURE_OPENAI_API_KEY", "AZURE_AI_SEARCH_API_KEY")):
            return "FAIL", "API-key settings are populated. This workshop uses Entra authentication; clear key settings locally."
        model_error = model_environment_error(env)
        if model_error:
            return "FAIL", model_error
        return "PASS", "Required settings and configured model roles satisfy local policy; deployment metadata and Claude-route access need separate checks. Values are omitted."
    operations = {
        "RC-PYTHON": lambda: ("PASS", "Python 3.13 runtime is active.") if sys.version_info[:2] == (3, 13) else ("FAIL", "Use Python 3.13 and the workshop virtual environment."),
        "RC-PINS": lambda: pin_check(root), "RC-ENV": environment,
        "RC-AZURE-LOGIN": probes.login, "RC-FOUNDRY-ENDPOINT": probes.endpoint,
        "RC-MODEL-CHAT": lambda: probes.models(primary_model_keys(env), get("deployments", probes.deployments)),
        "RC-MODEL-EMBEDDING": lambda: probes.models(["EMBEDDING_MODEL_DEPLOYMENT_NAME"], get("deployments", probes.deployments), family="embedding"),
        "RC-MODEL-ROUTER": lambda: probes.models(["AZURE_AI_LIGHT_MODEL_DEPLOYMENT_NAME", "AZURE_AI_MODEL_DEPLOYMENT_NAME", "AZURE_AI_AGENTIC_MODEL_DEPLOYMENT_NAME"], get("deployments", probes.deployments)),
        "RC-REGION-QUOTA": lambda: probes.quota(get("deployments", probes.deployments)),
        "RC-RBAC": probes.rbac, "RC-SEARCH": probes.search,
        "RC-STORAGE-NETWORK": lambda: probes.storage(get("connections", probes.connections)),
        "RC-APP-INSIGHTS": lambda: probes.insights(get("connections", probes.connections)),
        "RC-PREVIEW": lambda: ("UNKNOWN", "Preview availability is feature-, region- and tenant-specific. No general preview flag proves access; verify the selected module's public-preview prerequisites."),
    }
    results = []
    selected = set(modules or [])
    # Login first when cloud checks are selected; local/readiness-only reports do
    # not inspect Azure. Other probes must not cross an unverified tenant boundary.
    login_result = None
    cloud_ids = {"RC-AZURE-LOGIN", "RC-FOUNDRY-ENDPOINT", "RC-MODEL-CHAT", "RC-MODEL-EMBEDDING", "RC-MODEL-ROUTER", "RC-REGION-QUOTA", "RC-RBAC", "RC-SEARCH", "RC-STORAGE-NETWORK", "RC-APP-INSIGHTS", "RC-APIM", "RC-FUNCTIONS", "RC-AKS", "RC-COSMOS", "RC-SQL"}
    needs_cloud = any(c["id"] in cloud_ids and (not selected or selected.intersection(c["modules"])) for c in mapping["checks"])
    if not demo and needs_cloud:
        try:
            login_result = probes.login()
        except Exception as exc:
            login_result = ("UNKNOWN", str(exc) if isinstance(exc, ProbeError) else "Sign-in inspection failed; details are withheld to protect identifiers.")
    for check in mapping["checks"]:
        cid = check["id"]
        if selected and not selected.intersection(check["modules"]):
            status, message = "SKIP", "Not selected for this report."
        elif demo:
            status = {"RC-STORAGE-NETWORK": "UNKNOWN", "RC-FABRIC": "SKIP", "RC-M365-CONSENT": "SKIP", "RC-PREVIEW": "UNKNOWN"}.get(cid, "PASS")
            message = "SYNTHETIC DEMO: example result only; no environment was inspected."
        else:
            try:
                status, message = login_result if cid == "RC-AZURE-LOGIN" else operations.get(cid, lambda: optional_check(cid, env, probes))()
            except Exception as exc:
                status = "UNKNOWN"
                message = str(exc) if isinstance(exc, ProbeError) else "Probe failed; details are withheld to protect credentials and identifiers."
        scope = sorted(selected.intersection(check["modules"])) if selected else check["modules"]
        result = {"id": cid, "title": check["title"], "status": status, "message": message, "modules": scope, "remediation": check.get("remediation", "Read the module prerequisites.")}
        if cid in MODEL_POLICY_CHECKS and not demo:
            result["modelPolicy"] = model_policy_context(env)
        results.append(result)
    return {"schemaVersion": 1, "mode": "demo" if demo else "live", "offline": offline,
            "generatedAt": datetime.now(timezone.utc).isoformat(), "selectedModules": sorted(selected),
            "summary": {status: sum(r["status"] == status for r in results) for status in sorted(STATUSES)}, "checks": results}


def write_report(report, output):
    output.mkdir(parents=True, exist_ok=True)
    (output / "readiness.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    esc = html.escape
    rows = "".join("<tr>" + "".join("<td>" + esc(str(value)) + "</td>" for value in (r["id"], r["title"], r["status"], r["message"], ", ".join(r["modules"]), r["remediation"])) + "</tr>" for r in report["checks"])
    title = "Synthetic readiness demo" if report["mode"] == "demo" else "Workshop readiness"
    document = f'''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
<style>body{{font:1rem/1.6 system-ui,sans-serif;color:#253247;background:#fff;margin:2rem;max-width:110rem}}h1{{color:#354f78}}.table-scroll{{overflow:auto}}table{{border-collapse:collapse;min-width:65rem;width:100%}}td,th{{text-align:left;vertical-align:top;padding:.7rem;border:1px solid #b7becb}}th{{background:#edf0f8}}p{{max-width:75ch}}a{{color:#433a8b}}</style>
<main><h1>{title}</h1><p>{'SYNTHETIC DATA ONLY. These results cannot authorize a validation run.' if report['mode'] == 'demo' else 'Read-only prerequisite inspection. PASS describes only the stated probe. UNKNOWN and SKIP do not establish readiness. No resources or role assignments were changed.'}</p>
<p>Generated {esc(report['generatedAt'])}. {esc(' | '.join(k + ': ' + str(v) for k,v in report['summary'].items()))}</p>
<div class="table-scroll" tabindex="0" role="region" aria-label="Readiness checks, scroll horizontally for all columns"><table><caption>Prerequisite checks and affected modules</caption><thead><tr><th scope="col">ID</th><th scope="col">Check</th><th scope="col">Status</th><th scope="col">Evidence scope</th><th scope="col">Modules</th><th scope="col">Next step</th></tr></thead><tbody>{rows}</tbody></table></div></main></html>'''
    (output / "readiness.html").write_text(document, encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true")
    mode.add_argument("--offline", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=ROOT / ".readiness")
    parser.add_argument("--env-file", type=Path, default=ROOT / ".env")
    parser.add_argument("--mapping", type=Path, default=ROOT / "website/data/readiness-mapping.json")
    parser.add_argument("--modules", nargs="+")
    parser.add_argument("--timeout", type=int, default=90)
    args = parser.parse_args(argv)
    if not 1 <= args.timeout <= 300:
        parser.error("--timeout must be between 1 and 300 seconds")
    try:
        mapping = load_mapping(args.mapping, ROOT)
        all_modules = {json.loads(p.read_text(encoding="utf-8"))["id"] for p in (ROOT / "website/data/modules").glob("*.json")}
        if args.modules and not set(args.modules) <= all_modules:
            raise ValueError("Unknown selected module.")
        report = evaluate(ROOT, mapping, {} if args.demo else read_env(args.env_file), demo=args.demo, offline=args.offline, timeout=args.timeout, modules=args.modules)
        write_report(report, args.output_dir)
    except Exception:
        print("Readiness could not generate a report. Check input files, mapping and output permissions; private details are withheld.", file=sys.stderr)
        return 2
    print(("DEMO " if args.demo else "") + " ".join(k + "=" + str(v) for k, v in report["summary"].items()))
    print("Reports: readiness.json and readiness.html in the requested output directory.")
    if args.demo:
        return 0
    selected_checks = [r for r in report["checks"] if not args.modules or set(args.modules).intersection(r["modules"])]
    return 0 if all(r["status"] == "PASS" for r in selected_checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
