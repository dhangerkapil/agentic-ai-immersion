"""Create/update a versioned Foundry Toolbox for the Benefits Concierge (toolbox-as-code).

The toolbox definition lives in source control and is deployed through CI
(.github/workflows/build-deploy.yml). Because the toolbox endpoint is stable, the
agent picks up tool changes without redeployment.

Uses the GA `project_client.toolboxes` operations and toolbox tool models in
azure-ai-projects 2.12 (no `allow_preview` needed).
Run via CI or locally:  python src/tools/toolbox_config.py

Learn more: https://learn.microsoft.com/azure/foundry/agents/how-to/tools/toolbox
"""
import os
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import CodeInterpreterToolboxTool, ToolboxTool, WebSearchToolboxTool
from azure.identity import DefaultAzureCredential
from dotenv import load_dotenv

_AGENTOPS = Path(__file__).resolve().parent.parent.parent
# Same order in every AgentOps entry point: AgentOps/.env wins, the repo-root .env fills gaps.
load_dotenv(_AGENTOPS / ".env")
load_dotenv(_AGENTOPS.parent / ".env")

TOOLBOX_NAME = os.environ.get("TOOLBOX_NAME", "benefits-concierge-tools")
TOOLBOX_DESCRIPTION = "Tools for the employee benefits concierge: web search + code interpreter."


def toolbox_tools() -> list[ToolboxTool]:
    """The versioned tool set. Each tool needs a unique name when more than one is present."""
    return [
        WebSearchToolboxTool(name="web_search"),
        CodeInterpreterToolboxTool(name="code_interpreter"),
    ]


def main() -> None:
    endpoint = os.environ["FOUNDRY_PROJECT_ENDPOINT"]
    with AIProjectClient(endpoint=endpoint, credential=DefaultAzureCredential()) as client:
        version = client.toolboxes.create_version(
            TOOLBOX_NAME,
            description=TOOLBOX_DESCRIPTION,
            tools=toolbox_tools(),
        )
        print(f"Created toolbox '{TOOLBOX_NAME}' version: {version.version}")
        client.toolboxes.update(TOOLBOX_NAME, default_version=version.version)
        print(f"Default version of '{TOOLBOX_NAME}' is now: {version.version}")


if __name__ == "__main__":
    main()