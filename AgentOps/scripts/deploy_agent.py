"""Code-deploy the Benefits Concierge as a Foundry hosted agent, or roll it back.

Deploy (CI on merge to main):
    python scripts/deploy_agent.py deploy
  Zips src/ + requirements.txt, calls agents.create_version_from_code(...) with a
  HostedAgentDefinition (code configuration, protocol responses 2.0.0), waits until the
  remote build reports the version active, then routes 100% of traffic to it with
  agents.update_details(...). A failed or timed-out build leaves routing unchanged.

Rollback (manual workflow):
    python scripts/deploy_agent.py rollback --version <known-good version>
  Routes 100% of traffic back to an existing version whose status is active.
  Nothing is rebuilt or deleted.

Hosted smoke test (CI, after deploy):
    python scripts/deploy_agent.py smoke
  Sends one request to the agent's own endpoint (which routes 100% to the deployed
  version) and requires a completed, non-empty response.

Requires FOUNDRY_PROJECT_ENDPOINT and an Entra identity with the Azure AI User role.

Learn more: https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import time
import zipfile
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointConfig,
    CodeConfiguration,
    FixedRatioVersionSelectionRule,
    HostedAgentDefinition,
    ProtocolVersionRecord,
    VersionSelector,
)
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RUNTIME = "python_3_13"
ENTRY_POINT = ["python", "src/agents/agent.py"]
PROTOCOL = "responses"
PROTOCOL_VERSION = "2.0.0"
PACKAGE_FILES = ("requirements.txt",)
PACKAGE_DIRS = ("src",)
ACTIVE = "active"
CREATING = "creating"
BUILD_TIMEOUT_SECONDS = 1200
POLL_SECONDS = 15
SMOKE_PROMPT = "Which benefits categories do you help with? Answer in one sentence."
SMOKE_MIN_CHARS = 10


def load_config() -> dict:
    return json.loads((ROOT / "src" / "agents" / "agent_config.json").read_text(encoding="utf-8"))


def build_code_zip(root: Path = ROOT) -> bytes:
    """Zip the deployable code (src/ and requirements.txt) with stable ordering and timestamps."""
    paths = [root / name for name in PACKAGE_FILES]
    for folder in PACKAGE_DIRS:
        paths += [p for p in (root / folder).rglob("*") if p.is_file() and "__pycache__" not in p.parts]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(paths):
            info = zipfile.ZipInfo(path.relative_to(root).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, path.read_bytes())
    return buffer.getvalue()


def build_definition(model: str, toolbox_name: str = "") -> HostedAgentDefinition:
    env = {"AZURE_AI_MODEL_DEPLOYMENT_NAME": model, "PYTHONNOUSERSITE": "1"}
    if toolbox_name:
        env["TOOLBOX_NAME"] = toolbox_name
    return HostedAgentDefinition(
        cpu="0.5",
        memory="1Gi",
        environment_variables=env,
        code_configuration=CodeConfiguration(
            runtime=RUNTIME, entry_point=ENTRY_POINT, dependency_resolution="remote_build"
        ),
        protocol_versions=[ProtocolVersionRecord(protocol=PROTOCOL, version=PROTOCOL_VERSION)],
    )


def route_all_traffic(version: str) -> AgentEndpointConfig:
    return AgentEndpointConfig(
        version_selector=VersionSelector(
            version_selection_rules=[FixedRatioVersionSelectionRule(agent_version=version, traffic_percentage=100)]
        )
    )


def code_stream(code: bytes, agent_name: str) -> io.BytesIO:
    """The SDK requires the upload stream to carry a ``name`` ending in ``.zip`` (multipart filename)."""
    stream = io.BytesIO(code)
    stream.name = f"{agent_name}.zip"
    return stream


def version_status(client: AIProjectClient, agent_name: str, version: str) -> str:
    return str(client.agents.get_version(agent_name=agent_name, agent_version=version)["status"])


def wait_until_active(
    client: AIProjectClient,
    agent_name: str,
    version: str,
    timeout_seconds: float = BUILD_TIMEOUT_SECONDS,
    poll_seconds: float = POLL_SECONDS,
) -> None:
    """Poll the version until the remote build is active; raise on any other non-creating state or timeout."""
    deadline = time.monotonic() + timeout_seconds
    while True:
        status = version_status(client, agent_name, version)
        print(f"Version {version} status: {status}")
        if status == ACTIVE:
            return
        if status != CREATING:
            raise RuntimeError(f"Agent '{agent_name}' version {version} ended with status '{status}'")
        if time.monotonic() >= deadline:
            raise TimeoutError(f"Agent '{agent_name}' version {version} not active after {timeout_seconds}s")
        time.sleep(poll_seconds)


def deploy(client: AIProjectClient, agent_name: str, model: str, toolbox_name: str) -> str:
    code = build_code_zip()
    details = client.agents.create_version_from_code(
        agent_name,
        definition=build_definition(model, toolbox_name),
        code=code_stream(code, agent_name),
        code_zip_sha256=hashlib.sha256(code).hexdigest(),
        description=f"Code deploy {os.environ.get('GITHUB_SHA', 'local')[:12]}",
    )
    # Traffic moves only once the remote build is active; on failure the current routing is untouched.
    wait_until_active(client, agent_name, details.version)
    client.agents.update_details(agent_name, agent_endpoint=route_all_traffic(details.version))
    print(f"Deployed '{agent_name}' version {details.version}; 100% of traffic routed to it.")
    return details.version


def rollback(client: AIProjectClient, agent_name: str, version: str) -> None:
    status = version_status(client, agent_name, version)
    if status != ACTIVE:
        raise RuntimeError(f"Refusing rollback: version {version} is '{status}', not '{ACTIVE}'")
    client.agents.update_details(agent_name, agent_endpoint=route_all_traffic(version))
    print(f"Rolled back '{agent_name}': 100% of traffic routed to version {version}.")


def routed_versions(client: AIProjectClient, agent_name: str) -> list[tuple[str, int]]:
    endpoint = client.agents.get(agent_name=agent_name).as_dict().get("agent_endpoint") or {}
    rules = (endpoint.get("version_selector") or {}).get("version_selection_rules") or []
    return [(str(r.get("agent_version")), int(r.get("traffic_percentage", 0))) for r in rules]


def smoke(client: AIProjectClient, agent_name: str, model: str, expected_version: str = "") -> str:
    """Invoke the hosted agent's endpoint and require a real answer from the routed version."""
    if expected_version:
        routes = routed_versions(client, agent_name)
        if routes != [(expected_version, 100)]:
            raise RuntimeError(f"Endpoint routing {routes} does not send 100% to version {expected_version}")
    openai_client = client.get_openai_client(agent_name=agent_name)
    response = openai_client.responses.create(input=SMOKE_PROMPT, model=model)
    if response.status != "completed" or len(response.output_text.strip()) <= SMOKE_MIN_CHARS:
        raise RuntimeError(f"Hosted smoke test failed: status={response.status!r}")
    print("HOSTED SMOKE: PASS ->", response.output_text[:160])
    return response.output_text


def main() -> None:
    # Same order in every AgentOps entry point: AgentOps/.env wins, the repo-root .env fills gaps.
    load_dotenv(ROOT / ".env")
    load_dotenv(ROOT.parent / ".env")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("deploy")
    sm = sub.add_parser("smoke", help="invoke the deployed hosted agent endpoint once")
    sm.add_argument("--expect-version", default="", help="fail unless 100%% of traffic routes to this version")
    rb = sub.add_parser("rollback")
    rb.add_argument("--version", required=True)
    args = parser.parse_args()

    cfg = load_config()
    agent_name = os.environ.get("AGENT_NAME") or cfg["name"]
    model = os.environ.get("AZURE_AI_MODEL_DEPLOYMENT_NAME") or cfg["model"]
    toolbox_name = os.environ.get("TOOLBOX_NAME", "").strip()
    print(f"Agent '{agent_name}', model '{model}', TOOLBOX_NAME '{toolbox_name or '(none)'}'")
    with AIProjectClient(
        endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential(), allow_preview=True
    ) as client:
        if args.command == "deploy":
            version = deploy(client, agent_name, model, toolbox_name)
            if out := os.environ.get("GITHUB_OUTPUT"):
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(f"agent_version={version}\n")
        elif args.command == "smoke":
            smoke(client, agent_name, model, args.expect_version)
        else:
            rollback(client, agent_name, args.version)


if __name__ == "__main__":
    main()
