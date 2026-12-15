"""Code-deploy the Benefits Concierge as a Foundry hosted agent, or roll it back.

Deploy (CI on merge to main):
    python scripts/deploy_agent.py deploy
  Zips src/ + requirements.txt, calls agents.create_version_from_code(...) with a
  HostedAgentDefinition (code configuration, protocol responses 2.0.0), then routes
  100% of traffic to the new version with agents.update_details(...).

Rollback (manual workflow):
    python scripts/deploy_agent.py rollback --version <known-good version>
  Routes 100% of traffic back to an existing version. Nothing is rebuilt or deleted.

Requires FOUNDRY_PROJECT_ENDPOINT and an Entra identity with the Azure AI User role.

Learn more: https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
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


def deploy(client: AIProjectClient, agent_name: str, model: str, toolbox_name: str) -> str:
    code = build_code_zip()
    details = client.agents.create_version_from_code(
        agent_name,
        definition=build_definition(model, toolbox_name),
        code=io.BytesIO(code),
        code_zip_sha256=hashlib.sha256(code).hexdigest(),
        description=f"Code deploy {os.environ.get('GITHUB_SHA', 'local')[:12]}",
    )
    client.agents.update_details(agent_name, agent_endpoint=route_all_traffic(details.version))
    print(f"Deployed '{agent_name}' version {details.version}; 100% of traffic routed to it.")
    return details.version


def rollback(client: AIProjectClient, agent_name: str, version: str) -> None:
    client.agents.get_version(agent_name, version)  # fail fast if the version does not exist
    client.agents.update_details(agent_name, agent_endpoint=route_all_traffic(version))
    print(f"Rolled back '{agent_name}': 100% of traffic routed to version {version}.")


def main() -> None:
    load_dotenv(ROOT.parent / ".env")
    load_dotenv(ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("deploy")
    rb = sub.add_parser("rollback")
    rb.add_argument("--version", required=True)
    args = parser.parse_args()

    cfg = load_config()
    agent_name = os.environ.get("AGENT_NAME") or cfg["name"]
    model = os.environ.get("AZURE_AI_MODEL_DEPLOYMENT_NAME") or cfg["model"]
    toolbox_name = os.environ.get("TOOLBOX_NAME", "").strip()
    with AIProjectClient(endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"], credential=DefaultAzureCredential()) as client:
        if args.command == "deploy":
            version = deploy(client, agent_name, model, toolbox_name)
            if out := os.environ.get("GITHUB_OUTPUT"):
                with open(out, "a", encoding="utf-8") as fh:
                    fh.write(f"agent_version={version}\n")
        else:
            rollback(client, agent_name, args.version)


if __name__ == "__main__":
    main()
