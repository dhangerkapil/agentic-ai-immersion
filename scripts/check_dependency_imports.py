"""Check installed direct pins and the imports used by the workshop.

Run with the workshop virtual environment, after installing requirements.txt:
    python scripts/check_dependency_imports.py --json-output .validation-run/imports.json

This is an offline check: it installs nothing and makes no Azure calls. Import
output and exception messages are suppressed because third-party code can print
environment values. Failures identify the check and exception type instead.
"""

from __future__ import annotations

import argparse
import contextlib
from datetime import datetime, timezone
import importlib
from importlib import metadata
import io
import json
from pathlib import Path
import re
import sys



# Package names and import names differ. A colon also checks an exported symbol.
# Keep this explicit: an unknown direct dependency must not silently pass.
IMPORTS: dict[str, tuple[str, ...]] = {
    "azure-ai-projects": (
        "azure.ai.projects:AIProjectClient",
        "azure.ai.projects.models:PromptAgentDefinition",
    ),
    "azure-ai-evaluation": ("azure.ai.evaluation",),
    "azure-identity": ("azure.identity:AzureCliCredential", "azure.identity.aio"),
    "azure-core": ("azure.core",),
    "azure-search-documents": (
        "azure.search.documents",
        "azure.search.documents.indexes",
    ),
    "azure-mgmt-core": ("azure.mgmt.core",),
    "openai": (
        "openai",
        "openai.types.eval_create_params:DataSourceConfigCustom",
        "openai.types.evals.run_create_response:RunCreateResponse",
        "openai.types.evals.run_retrieve_response:RunRetrieveResponse",
    ),
    "agent-framework-core": ("agent_framework:Agent", "agent_framework.observability"),
    "agent-framework-foundry": ("agent_framework.foundry:FoundryChatClient",),
    "agent-framework-openai": ("agent_framework.openai:OpenAIChatClient",),
    "agent-framework-orchestrations": ("agent_framework.orchestrations:SequentialBuilder",),
    "agent-framework-foundry-hosting": (
        "agent_framework_foundry_hosting:InvocationsHostServer",
        "agent_framework_foundry_hosting:ResponsesHostServer",
    ),
    "agent-framework-azure-ai-search": ("agent_framework.azure:AzureAISearchContextProvider",),
    "agent-framework-redis": ("agent_framework.redis:RedisHistoryProvider",),
    "azure-ai-agentserver-core": ("azure.ai.agentserver.core",),
    "azure-ai-agentserver-responses": ("azure.ai.agentserver.responses",),
    "azure-ai-agentserver-invocations": ("azure.ai.agentserver.invocations",),
    "mcp": ("mcp",),
    "python-dotenv": ("dotenv",),
    "aiohttp": ("aiohttp",),
    "pydantic": ("pydantic",),
    "requests": ("requests",),
    "httpx": ("httpx",),
    "httpx2": ("httpx2",),
    "pywin32": ("win32api", "win32com.client"),
    "pywinpty": ("winpty",),
    # Jupyter is a distribution that collects these runnable components.
    "jupyter": ("jupyter_core", "jupyter_client", "jupyterlab", "notebook"),
    "ipykernel": ("ipykernel",),
    "nbconvert": ("nbconvert",),
    "pexpect": ("pexpect",),
    # ptyprocess needs Unix's fcntl module; still verify its installed pin on Windows.
    "ptyprocess": () if sys.platform == "win32" else ("ptyprocess",),
    "pytest": ("pytest",),
    "pytest-asyncio": ("pytest_asyncio",),
    "azure-monitor-opentelemetry": ("azure.monitor.opentelemetry",),
    "microsoft-opentelemetry": ("microsoft.opentelemetry",),
    "opentelemetry-api": ("opentelemetry.trace",),
    "opentelemetry-sdk": ("opentelemetry.sdk.trace",),
    "opentelemetry-exporter-otlp": (
        "opentelemetry.exporter.otlp.proto.grpc.trace_exporter",
        "opentelemetry.exporter.otlp.proto.http.trace_exporter",
    ),
    # T1-12 Copilot SDK notebook (agent-framework/agents/10-copilot-sdk-agent.ipynb).
    "microsoft-copilot-sdk": (
        "copilot:CopilotClient",
        "copilot:RuntimeConnection",
        "copilot.rpc:PermissionDecisionReject",
    ),
    # T2-10 Cosmos DB and T2-08 Azure SQL data modules.
    "azure-cosmos": ("azure.cosmos:CosmosClient",),
    "mssql-python": ("mssql_python:connect",),
    # T5-02 isolated extra (agent-framework/middleware/requirements-hooks.in); not in the root lock.
    "agent-hooks-sdk": ("agent_hooks:InterceptionEmitter", "agent_hooks:Verdict", "agent_hooks:ApprovalResolution"),
}


def check_dependencies(requirements: Path, expected_python: str, progress: bool = False) -> list[dict[str, str]]:
    """Collect all failures, including missing distributions and import errors."""
    checks: list[dict[str, str]] = []

    def record(kind: str, name: str, status: str, detail: str = "") -> None:
        checks.append({"kind": kind, "name": name, "status": status, "detail": detail})
        if progress:
            print(f"{status} {kind} {name}" + (f" - {detail}" if detail else ""), flush=True)

    actual_python = f"{sys.version_info.major}.{sys.version_info.minor}"
    record(
        "runtime", "python", "PASS" if actual_python == expected_python else "FAIL",
        f"installed {sys.version.split()[0]}; expected {expected_python}",
    )
    try:
        from packaging.requirements import Requirement
        from packaging.utils import canonicalize_name
        from packaging.version import Version
    except ImportError:
        record("configuration", "packaging", "FAIL", "Requirement parser is not installed")
        return checks

    try:
        lines = requirements.read_text(encoding="utf-8-sig").splitlines()
    except OSError as error:
        record("configuration", "requirements", "FAIL", type(error).__name__)
        return checks

    active_count = 0
    seen: set[str] = set()
    for number, raw in enumerate(lines, start=1):
        line = re.split(r"\s+#", raw, maxsplit=1)[0].strip()
        if not line or line.startswith("#"):
            continue
        try:
            requirement = Requirement(line)
            name = canonicalize_name(requirement.name)
            pins = list(requirement.specifier)
            if requirement.url or len(pins) != 1 or pins[0].operator != "==" or "*" in pins[0].version:
                raise ValueError("An exact pin is required")
            expected = Version(pins[0].version)
            applies = requirement.marker is None or requirement.marker.evaluate()
        except Exception as error:
            record("configuration", f"requirements line {number}", "FAIL", type(error).__name__)
            continue
        if not applies:
            record("marker", name, "SKIP", "Requirement marker does not match this platform")
            continue
        active_count += 1
        if name in seen:
            record("configuration", name, "FAIL", "Duplicate active direct requirement")
            continue
        seen.add(name)
        try:
            installed = Version(metadata.version(name))
            record(
                "version", name, "PASS" if installed == expected else "FAIL",
                f"installed {installed}; expected {expected}",
            )
        except metadata.PackageNotFoundError:
            record("version", name, "FAIL", f"Not installed; expected {expected}")
        except Exception as error:
            record("version", name, "FAIL", type(error).__name__)

        targets = IMPORTS.get(name)
        if targets is None:
            record("configuration", name, "FAIL", "Add this dependency's imports to IMPORTS")
            continue
        if not targets:
            record("import", name, "SKIP", "Unix-only module; distribution version was checked")
        for target in targets:
            module_name, _, attribute = target.partition(":")
            if progress:
                print(f"CHECK import {target}", flush=True)
            try:
                # Never echo third-party diagnostics or arbitrary exception text.
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    module = importlib.import_module(module_name)
                    if attribute:
                        getattr(module, attribute)
                record("import", target, "PASS")
            except Exception as error:
                record("import", target, "FAIL", type(error).__name__)
    if active_count == 0:
        record("configuration", "requirements", "FAIL", "No active exact direct pins found")
    return checks


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--requirements", type=Path,
        default=Path(__file__).resolve().parents[1] / "requirements.in",
    )
    parser.add_argument("--expected-python", default="3.13", help="Expected major.minor runtime")
    parser.add_argument("--json-output", type=Path, help="Optional CI evidence output file")
    parser.add_argument("--progress", action="store_true", help="Print each check immediately to locate slow imports")
    args = parser.parse_args()
    if not re.fullmatch(r"\d+\.\d+", args.expected_python):
        parser.error("--expected-python must have the form major.minor")

    checks = check_dependencies(args.requirements, args.expected_python, args.progress)
    counts = {status: sum(check["status"] == status for check in checks) for status in ("PASS", "FAIL", "SKIP")}
    report = {
        "schema_version": 1,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "python_version": sys.version.split()[0],
        "expected_python": args.expected_python,
        "passed": counts["FAIL"] == 0,
        "counts": counts,
        "checks": checks,
    }
    for check in ([] if args.progress else checks):
        detail = f" - {check['detail']}" if check["detail"] else ""
        print(f"{check['status']} {check['kind']} {check['name']}{detail}")
    print("RESULT " + " ".join(f"{status}={count}" for status, count in counts.items()))
    if args.json_output:
        try:
            args.json_output.parent.mkdir(parents=True, exist_ok=True)
            args.json_output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        except OSError as error:
            print(f"FAIL output json - {type(error).__name__}")
            return 1
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
