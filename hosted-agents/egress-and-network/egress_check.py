"""Helpers for module T5-06 (hosted-agent network egress guardrail). Runs on your machine, not in the agent.

* ``build_policy`` makes the RAI policy body (``Microsoft.CognitiveServices/accounts/raiPolicies``,
  API 2026-09-01) with an ``egressPolicy`` allow-list, and ``check_hosts`` applies the documented
  host rules offline (no scheme, no path, wildcard only as a leading ``*.``).
* ``stored_rules`` reads a policy back and returns what the service stored, for asserts.
* ``source_zip`` / ``definition`` / ``upload_version`` deploy the folder as a source-code hosted agent
  (remote build, no container registry), with the guardrail attached by its full resource ID.
* ``probe_results`` reads the agent's ``egress_probe`` tool results from a Responses reply.

``python egress_check.py`` runs the offline self-test (no Azure calls).
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARM_API = "2026-09-01"
# Contoso's approved market-data sources (public reference-rate publishers).
MARKET_DATA_HOSTS = ("www.ecb.europa.eu", "data-api.ecb.europa.eu", "www.federalreserve.gov")
ALLOWED_PROBE = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
BLOCKED_PROBE = "https://example.com/"
PACKAGE = ("main.py", "requirements.txt")
_HOST = re.compile(r"^(\*\.)?([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def check_hosts(hosts) -> list[str]:
    """Return the hosts that break the documented rule (no scheme, no path, no port, leading wildcard only)."""
    return [h for h in hosts if not _HOST.match(h or "")]


def content_filters() -> list[dict]:
    """contentFilters is required on every RAI policy (HTTP 400 otherwise); Learn's baseline set."""
    harm = [{"name": n, "severityThreshold": "Medium", "blocking": True, "enabled": True, "source": s}
            for n in ("Hate", "Sexual", "Violence", "Selfharm") for s in ("Prompt", "Completion")]
    return harm + [{"name": "Jailbreak", "blocking": True, "enabled": True, "source": "Prompt"}]


def build_policy(mode: str, hosts=MARKET_DATA_HOSTS, extra_hosts=()) -> dict:
    """RAI policy body: default-deny egress with one Allow rule per host. mode is "Audit" or "Enforced"."""
    if mode not in ("Audit", "Enforced"):
        raise ValueError("mode must be Audit or Enforced")
    all_hosts = list(dict.fromkeys([*hosts, *extra_hosts]))
    bad = check_hosts(all_hosts)
    if bad:
        raise ValueError(f"invalid egress hosts (no scheme, path or port allowed): {bad}")
    rules = [{"name": f"allow-{i + 1}", "ruleType": "Fqdn", "match": {"host": h}, "action": {"actionType": "Allow"}}
             for i, h in enumerate(all_hosts)]
    return {
        "tags": {"project": "agentic-ai-immersion", "createdBy": "workshop-t5-06"},
        "properties": {
            "mode": "Blocking",
            "basePolicyName": "Microsoft.DefaultV2",
            "contentFilters": content_filters(),
            "egressPolicy": {"mode": mode, "defaultAction": "Deny", "rules": rules},
        },
    }


def stored_rules(policy_json: dict) -> tuple[str, str, list[tuple[str, str]]]:
    """(mode, defaultAction, [(host, action)]) as the service stored them."""
    egress = (policy_json.get("properties") or {}).get("egressPolicy") or {}
    rules = [((r.get("match") or {}).get("host"), (r.get("action") or {}).get("actionType")) for r in egress.get("rules") or []]
    return egress.get("mode"), egress.get("defaultAction"), rules


def source_zip(folder: Path = HERE) -> bytes:
    """main.py and requirements.txt at the ZIP root, fixed timestamps (same bytes every time)."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in PACKAGE:
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, (folder / name).read_bytes())
    return buf.getvalue()


def definition(policy_id: str, model: str):
    from azure.ai.projects.models import CodeConfiguration, HostedAgentDefinition, ProtocolVersionRecord, RaiConfig

    if "/raiPolicies/" not in policy_id or not policy_id.startswith("/subscriptions/"):
        raise ValueError("rai_policy_name must be the policy's full resource ID (a bare name fails open)")
    return HostedAgentDefinition(
        cpu="0.5", memory="1Gi",
        environment_variables={"AZURE_AI_MODEL_DEPLOYMENT_NAME": model, "PYTHONNOUSERSITE": "1"},
        code_configuration=CodeConfiguration(runtime="python_3_13", entry_point=["python", "main.py"],
                                             dependency_resolution="remote_build"),
        protocol_versions=[ProtocolVersionRecord(protocol="responses", version="2.0.0")],
        rai_config=RaiConfig(rai_policy_name=policy_id),
    )


def upload_version(project, credential, endpoint: str, agent_name: str, defn, code: bytes, description: str) -> str:
    """Create a version from the source ZIP with the SDK; returns the version id.

    Some corporate networks reset the SDK's multipart upload (``ConnectionResetError``). Then the same
    multipart request (a JSON ``metadata`` part and the ZIP ``code`` part) is sent once with ``curl``,
    with the token passed in a temporary header file, never on the command line.
    """
    from azure.core.exceptions import ServiceRequestError, ServiceResponseError

    sha = hashlib.sha256(code).hexdigest()
    stream = io.BytesIO(code)
    stream.name = f"{agent_name}.zip"
    try:
        details = project.agents.create_version_from_code(agent_name, definition=defn, code=stream,
                                                          code_zip_sha256=sha, description=description)
        return str(details.version)
    except (ServiceResponseError, ServiceRequestError) as exc:
        if not shutil.which("curl"):
            raise
        print(f"SDK upload failed ({type(exc).__name__}); resending the same request with curl.")
    meta = {"definition": defn.as_dict(), "description": description}
    token = credential.get_token("https://ai.azure.com/.default").token
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "metadata.json").write_text(json.dumps(meta), encoding="utf-8")
        (t / "code.zip").write_bytes(code)
        (t / "headers.txt").write_text(f"Authorization: Bearer {token}\nx-ms-code-zip-sha256: {sha}\n", encoding="utf-8")
        out = subprocess.run(
            ["curl", "-sS", "--max-time", "600", "-H", f"@{t / 'headers.txt'}", "-X", "POST",
             "-F", f"metadata=<{t / 'metadata.json'};type=application/json",
             "-F", f"code=@{t / 'code.zip'};filename={agent_name}.zip;type=application/octet-stream",
             "-w", "\n%{http_code}", f"{endpoint.rstrip('/')}/agents/{agent_name}/versions?api-version=v1"],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
    body, _, status = (out.stdout or "").rpartition("\n")
    if status.strip() != "200":
        raise RuntimeError(f"create version {agent_name}: HTTP {status.strip()} {body[:500]} {out.stderr[:300]}")
    return str(json.loads(body)["version"])


def wait_active(project, agent_name: str, version: str, timeout: float = 1200, poll: float = 15) -> float:
    """Poll the remote build until the version is active; returns the seconds it took."""
    start = time.monotonic()
    while True:
        status = str(project.agents.get_version(agent_name=agent_name, agent_version=version)["status"])
        if status == "active":
            return time.monotonic() - start
        if status != "creating":
            raise RuntimeError(f"{agent_name}:{version} ended with status {status!r}")
        if time.monotonic() - start > timeout:
            raise TimeoutError(f"{agent_name}:{version} not active after {timeout}s")
        time.sleep(poll)


def route_all(project, agent_name: str, version: str) -> None:
    from azure.ai.projects.models import AgentEndpointConfig, FixedRatioVersionSelectionRule, VersionSelector

    project.agents.update_details(agent_name, agent_endpoint=AgentEndpointConfig(version_selector=VersionSelector(
        version_selection_rules=[FixedRatioVersionSelectionRule(agent_version=version, traffic_percentage=100)])))


def probe_results(response) -> dict[str, dict]:
    """host -> {status, error} from the egress_probe tool outputs (falls back to the reply's `host -> status` lines)."""
    found: dict[str, dict] = {}
    for item in getattr(response, "output", None) or []:
        if getattr(item, "type", "") == "function_call_output":
            try:
                data = json.loads(getattr(item, "output", "") or "{}")
            except ValueError:
                continue
            if isinstance(data, dict) and data.get("host"):
                found[data["host"]] = {"status": data.get("status"), "error": data.get("error"), "source": "tool output"}
    if not found:
        for host, status in re.findall(r"([a-z0-9.-]+\.[a-z]{2,})\s*->\s*(\d{3}|None)", getattr(response, "output_text", "") or ""):
            found[host] = {"status": None if status == "None" else int(status), "error": None, "source": "reply text"}
    return found


def _self_test() -> None:
    body = build_policy("Audit")
    mode, default, rules = stored_rules(body)
    assert (mode, default) == ("Audit", "Deny") and [h for h, _ in rules] == list(MARKET_DATA_HOSTS)
    assert all(a == "Allow" for _, a in rules) and body["properties"]["contentFilters"]
    assert stored_rules(build_policy("Enforced"))[0] == "Enforced"
    assert check_hosts(["https://www.ecb.europa.eu", "www.ecb.europa.eu/stats", "host:443", "a.*.com"]) == [
        "https://www.ecb.europa.eu", "www.ecb.europa.eu/stats", "host:443", "a.*.com"]
    assert check_hosts(["*.ecb.europa.eu", "www.federalreserve.gov"]) == []
    for bad in (lambda: build_policy("audit"), lambda: build_policy("Audit", hosts=["https://x.com"])):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("invalid policy accepted")
    try:
        definition("aai-t506-bare-name", "gpt-6.1-sol")
    except ValueError:
        pass
    else:
        raise AssertionError("bare policy name accepted")
    z = zipfile.ZipFile(io.BytesIO(source_zip()))
    assert sorted(z.namelist()) == sorted(PACKAGE) and source_zip() == source_zip()

    class R:  # a Responses reply with one tool output and a text line
        output = [type("I", (), {"type": "function_call_output", "output": json.dumps({"host": "example.com", "status": 403})})()]
        output_text = "www.ecb.europa.eu -> 200"
    assert probe_results(R()) == {"example.com": {"status": 403, "error": None, "source": "tool output"}}
    R.output = []
    assert probe_results(R())["www.ecb.europa.eu"]["status"] == 200
    print("egress_check self-test: PASS (policy body, host rules, full-ID guard, ZIP contents, result parsing)")


if __name__ == "__main__":
    _self_test()
