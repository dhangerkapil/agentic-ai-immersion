"""Readiness-gated workshop execution. Standard library; Jupyter is a child command.

Run the readiness checker first. Missing evidence never grants execution. A
dry run writes a plan without importing workshop SDKs or contacting Azure.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import time
import uuid

DEFAULT_AREAS = (
    "azure-ai-agents", "agent-framework", "observability-and-evaluations",
    "foundations", "knowledge-and-data", "models-and-multimodal",
    "security-and-governance", "agent-platform", "m365-and-teams",
    "hosted-agents", "AgentOps", "byouc",
)
EXCLUDED_PARTS = {".ipynb_checkpoints", ".venv", "venv", "node_modules", "my-hosted-agent", "__pycache__"}
MODULE_ID = re.compile(r"T[0-8]-\d{2}\Z")
CHECK_ID = re.compile(r"RC-[A-Z0-9][A-Z0-9-]*\Z")
READINESS_STATUSES = {"PASS", "FAIL", "UNKNOWN", "SKIP"}


# Load the same local policy as the checker, also when this file is imported by
# path (for tests). This uses no SDK, Azure call or environment mutation.
_policy_spec = importlib.util.spec_from_file_location("workshop_model_policy", Path(__file__).with_name("check_readiness.py"))
model_policy = importlib.util.module_from_spec(_policy_spec)
_policy_spec.loader.exec_module(model_policy)


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def repo_path(root: Path, value: str) -> tuple[str, Path]:
    """Accept repository-relative paths only, including when symlinks exist."""
    relative = PurePosixPath(value.replace("\\", "/"))
    if relative.is_absolute() or ".." in relative.parts or not relative.parts or ":" in value:
        raise ValueError("Catalog paths must stay inside the repository")
    path = (root / str(relative)).resolve()
    if not path.is_relative_to(root):
        raise ValueError("Catalog path resolves outside the repository")
    if relative.parts[0] not in DEFAULT_AREAS or any(p in EXCLUDED_PARTS for p in relative.parts):
        raise ValueError("Catalog path is outside the workshop content folders")
    return relative.as_posix(), path


def load_catalog(root: Path, modules_dir: Path, mapping_path: Path):
    modules = {}
    for file in sorted(modules_dir.glob("*.json")):
        module = read_json(file)
        if not isinstance(module, dict):
            raise ValueError("Module catalog entries must be objects")
        module_id = module.get("id", "")
        if not isinstance(module_id, str) or not MODULE_ID.fullmatch(module_id) or module_id in modules:
            raise ValueError("Invalid or duplicate module ID in catalog")
        if module.get("availability") not in {"available", "planned"}:
            raise ValueError(f"Invalid availability for {module_id}")
        for field in ("requires", "notebooks"):
            if not isinstance(module.get(field), list) or not all(isinstance(x, str) for x in module[field]):
                raise ValueError(f"{module_id}.{field} must be a string list")
        for path in module["notebooks"]:
            repo_path(root, path)
        modules[module_id] = module
    if not modules:
        raise ValueError("No module catalog files found")
    mapping = read_json(mapping_path)
    if not isinstance(mapping, dict) or mapping.get("schemaVersion") != 1 or not isinstance(mapping.get("checks"), list):
        raise ValueError("Readiness mapping must use schemaVersion 1 with checks")
    checks = {}
    requirements = {module_id: set(module["requires"]) for module_id, module in modules.items()}
    for check in mapping["checks"]:
        if not isinstance(check, dict):
            raise ValueError("Readiness mapping checks must be objects")
        check_id = check.get("id", "")
        if not isinstance(check_id, str) or not CHECK_ID.fullmatch(check_id) or check_id in checks:
            raise ValueError("Invalid or duplicate readiness ID in mapping")
        mapped_modules = check.get("modules")
        if not isinstance(mapped_modules, list) or not all(isinstance(x, str) and x in modules for x in mapped_modules):
            raise ValueError(f"Unknown module in mapping for {check_id}")
        checks[check_id] = check
        for module_id in mapped_modules:
            requirements[module_id].add(check_id)
    for module_id, required in requirements.items():
        if required - checks.keys():
            raise ValueError(f"Unknown readiness ID required by {module_id}")
    return modules, checks, requirements


def load_readiness(path: Path, checks: dict, dry_run: bool, max_age_hours: int):
    if not path.is_file():
        return {}, "Readiness report is missing; run Test-WorkshopReadiness.ps1 first"
    data = read_json(path)
    if not isinstance(data, dict) or data.get("schemaVersion") != 1 or data.get("mode") not in {"live", "demo"}:
        raise ValueError("Readiness report needs schemaVersion 1 and live/demo mode")
    if data["mode"] == "demo" and not dry_run:
        raise ValueError("Demo readiness is synthetic and cannot authorize execution")
    values = data.get("checks")
    if not isinstance(values, list):
        raise ValueError("Readiness report checks must be a list")
    selected = data.get("selectedModules", [])
    if not isinstance(selected, list) or not all(isinstance(x, str) and MODULE_ID.fullmatch(x) for x in selected):
        raise ValueError("Readiness report selectedModules must be a module ID list")
    results = {}
    for check in values:
        if not isinstance(check, dict):
            raise ValueError("Readiness report checks must be objects")
        check_id = check.get("id", "")
        if not isinstance(check_id, str) or check_id not in checks or check_id in results or check.get("status") not in READINESS_STATUSES:
            raise ValueError("Readiness report contains an unknown/duplicate ID or invalid status")
        scope = check.get("modules")
        if not isinstance(scope, list) or not all(isinstance(x, str) and MODULE_ID.fullmatch(x) for x in scope):
            raise ValueError("Each readiness check must name its checked modules")
        results[check_id] = {"status": check["status"], "modules": set(scope) & set(selected) if selected else set(scope),
                             "modelPolicy": check.get("modelPolicy")}
    try:
        timestamp = data["generatedAt"]
        if not isinstance(timestamp, str):
            raise ValueError("Timestamp must be a string")
        created = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if created.tzinfo is None:
            raise ValueError("Timestamp needs a timezone")
        age = (datetime.now(timezone.utc) - created).total_seconds()
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Readiness report needs an ISO generatedAt with timezone") from error
    if age > max_age_hours * 3600 or age < -300:
        return {}, "Readiness report is stale or has a future timestamp; rerun the checker"
    note = "Synthetic readiness: dry-run plan only" if data["mode"] == "demo" else ""
    return results, note


def discover(root: Path, modules: dict, areas: list[str], selected_modules: list[str] | None,
             skip_hosted: bool, skip_agentops: bool):
    if any(area not in DEFAULT_AREAS for area in areas):
        raise ValueError("Unknown area; select a workshop content folder")
    if selected_modules and set(selected_modules) - modules.keys():
        raise ValueError("Unknown selected module ID")
    selected = set(selected_modules or modules)
    # Shared notebooks inherit every applicable prerequisite, not just the
    # requirements of whichever module is easiest to run.
    owners: dict[str, set[str]] = {}
    for module_id, module in modules.items():
        for value in module["notebooks"]:
            relative, _ = repo_path(root, value)
            owners.setdefault(relative, set()).add(module_id)

    def owners_for(relative):
        return set().union(*(ids for prefix, ids in owners.items()
                            if relative == prefix or relative.startswith(prefix.rstrip("/") + "/")))

    items = {}

    def add(relative, kind, assigned=None, reason=""):
        ids = assigned if assigned is not None else owners_for(relative)
        if relative.split("/", 1)[0] not in areas or (selected_modules and not (ids & selected)):
            return
        if relative not in items:
            items[relative] = {"item": relative, "phase": relative.split("/", 1)[0], "kind": kind,
                               "modules": sorted(ids), "reason": reason}

    for area in areas:
        directory = root / area
        if not directory.is_dir():
            continue
        for path in sorted(directory.rglob("*.ipynb")):
            relative = path.relative_to(root).as_posix()
            if any(part in EXCLUDED_PARTS for part in path.relative_to(root).parts):
                continue
            repo_path(root, relative)
            add(relative, "notebook")
        if area == "hosted-agents" and not skip_hosted:
            for path in sorted(directory.rglob("test_local.py")):
                relative = path.relative_to(root).as_posix()
                if any(part in EXCLUDED_PARTS for part in path.relative_to(root).parts):
                    continue
                repo_path(root, relative)
                add(relative, "hosted-test")
        if area == "AgentOps" and not skip_agentops:
            add("AgentOps", "pytest")
    for relative, ids in owners.items():
        _, path = repo_path(root, relative)
        if relative.endswith(".ipynb") and not path.is_file():
            add(relative, "missing", ids, "Catalog notebook does not exist")
        elif not path.exists():
            add(relative, "missing", ids, "Catalog content folder does not exist")
        elif path.is_dir() and relative not in items and not any(k.startswith(relative + "/") for k in items):
            # A directory is not itself executable. Its presence is not a pass.
            reason = "No notebook or supported test entry point; review this module manually"
            if relative.startswith("hosted-agents/") and skip_hosted:
                reason = "Hosted tests excluded by --skip-hosted-tests"
            elif relative == "AgentOps" and skip_agentops:
                reason = "AgentOps tests excluded by --skip-agentops"
            add(relative, "documentation", ids, reason)
    return list(items.values())


def plan_item(item, modules, requirements, readiness, readiness_note, model_context=None):
    result = dict(item, status="READY", secs=0, log=None, exitCode=None)
    result["pass"] = False
    required = sorted(set().union(*(requirements[m] for m in item["modules"])))
    result["requires"] = required
    if item["kind"] == "missing":
        available = any(modules[m]["availability"] == "available" for m in item["modules"])
        result.update(status="FAIL" if available else "SKIP",
                      reason=item["reason"] + (" (available module)" if available else " (planned module)"))
    elif item["kind"] == "documentation":
        result["status"] = "SKIP"
    elif not item["modules"]:
        result.update(status="SKIP", reason="No module catalog owner; add the notebook and its requires before execution")
    elif not any(modules[m]["availability"] == "available" for m in item["modules"]):
        result.update(status="SKIP", reason="Module is planned; execution is not yet available")
    elif (not required and item["modules"] == ["T0-01"]
          and item["item"] == "foundations/0-readiness-check.ipynb" and item["kind"] == "notebook"):
        result["reason"] = "Local readiness bootstrap; this notebook establishes prerequisite evidence"
    elif not required:
        result.update(status="SKIP", reason="No readiness prerequisites mapped; module owner must define requires")
    else:
        missing = []
        for check in required:
            evidence = readiness.get(check, {})
            status = evidence.get("status", "MISSING")
            applicable = {m for m in item["modules"] if check in requirements[m]}
            if status != "PASS":
                missing.append(f"{check}={status}")
            elif (model_context is not None and check in model_policy.MODEL_POLICY_CHECKS
                  and evidence.get("modelPolicy") != model_context):
                missing.append(f"{check}=STALE-MODEL-CONFIG (rerun readiness for the current model policy and configuration)")
            elif not applicable <= evidence.get("modules", set()):
                missing.append(f"{check}=OUT-OF-SCOPE")
        if missing:
            result.update(status="SKIP", reason="Prerequisites not passed: " + ", ".join(missing))
            if readiness_note:
                result["reason"] += ". " + readiness_note
        else:
            result["reason"] = "All mapped prerequisites passed" + (". " + readiness_note if readiness_note else "")
    return result


def notebook_skip(path: Path):
    """Recognize the documented graceful-skip marker in executed notebook copies."""
    notebook = read_json(path)
    for cell in notebook.get("cells", []):
        for output in cell.get("outputs", []):
            text = output.get("text", "")
            if isinstance(text, list):
                text = "".join(text)
            if re.search(r"(?m)^\s*SKIP(?:PED)?\s*[:\-]", text):
                return True
    return False


def log_skip(path: Path, pytest=False):
    with path.open(encoding="utf-8", errors="replace") as handle:
        return any(re.search(r"^\s*SKIP(?:PED)?\s*[:\-]", line) or
                   (pytest and re.search(r"\b\d+ skipped\b", line)) for line in handle)


def execute_item(result, root: Path, run_directory: Path, kernel: str, timeout: int, startup_timeout=180):
    relative, source = repo_path(root, result["item"])
    token = hashlib.sha256(relative.encode()).hexdigest()[:12]
    log = run_directory / "logs" / (token + ".log")
    log.parent.mkdir(parents=True, exist_ok=True)
    output = run_directory / "notebooks" / (token + ".ipynb")
    before = hashlib.sha256(source.read_bytes()).hexdigest() if result["kind"] == "notebook" else None
    if result["kind"] == "notebook":
        output.parent.mkdir(parents=True, exist_ok=True)
        # Invoke nbconvert directly. The jupyter command launches another
        # process, which can outlive the timeout of its launcher.
        command = [sys.executable, "-m", "nbconvert", "--to", "notebook", "--execute", source.name,
                   "--output-dir", str(output.parent), "--output", output.name,
                   f"--ExecutePreprocessor.kernel_name={kernel}", f"--ExecutePreprocessor.timeout={timeout}",
                   f"--ExecutePreprocessor.startup_timeout={startup_timeout}"]
        cwd = source.parent
    elif result["kind"] == "hosted-test":
        command, cwd = [sys.executable, source.name], source.parent
    elif result["kind"] == "pytest":
        command, cwd = [sys.executable, "-m", "pytest", "-q", "tests/unit", "tests/integration"], source
    else:
        raise ValueError("Unsupported executable kind")
    started = time.monotonic()
    try:
        with log.open("w", encoding="utf-8") as handle:
            command_timeout = timeout + 30 + (startup_timeout if result["kind"] == "notebook" else 0)
            completed = subprocess.run(command, cwd=cwd, stdout=handle, stderr=subprocess.STDOUT,
                                       check=False, timeout=command_timeout)
        code = completed.returncode
        result.update(exitCode=code, status="PASS" if code == 0 else "FAIL",
                      reason="Execution completed" if code == 0 else "Execution failed; inspect the private per-item log")
        if code == 0 and result["kind"] == "notebook":
            if not output.is_file():
                result.update(status="FAIL", reason="Notebook command produced no executed copy")
            elif notebook_skip(output):
                result.update(status="SKIP", reason="Notebook printed a graceful SKIP marker; inspect its executed copy")
        elif code == 0 and log_skip(log, pytest=result["kind"] == "pytest"):
            result.update(status="SKIP", reason="Test reported skipped execution; inspect the private per-item log")
    except subprocess.TimeoutExpired:
        result.update(status="FAIL", reason="Execution exceeded the bounded item timeout")
    except OSError:
        result.update(status="FAIL", reason="Could not launch the execution command")
    if before is not None:
        unchanged = source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest() == before
        result["sourceUnchanged"] = unchanged
        if not unchanged:
            result.update(status="FAIL", reason="Source notebook changed during execution; no result is accepted")
    result.update(secs=round(time.monotonic() - started, 2), log=log.relative_to(run_directory).as_posix())
    result["pass"] = result["status"] == "PASS"
    return result


def write_reports(results, run_directory: Path, markdown_path: Path, json_path: Path, started, dry_run, expected_count=None):
    counts = dict.fromkeys(("PASS", "FAIL", "SKIP", "READY"), 0)
    counts.update(Counter(result["status"] for result in results))
    expected_count = len(results) if expected_count is None else expected_count
    finished = len(results) == expected_count
    complete = bool(results) and finished and not dry_run and counts["PASS"] == len(results)
    outcome = "RUNNING" if not finished else "PLAN" if dry_run else "PASS" if complete else "FAIL" if counts["FAIL"] else "INCOMPLETE"
    report = {"schemaVersion": 1, "mode": "dry-run" if dry_run else "execute", "startedAt": started,
              "completedAt": datetime.now(timezone.utc).isoformat() if finished else None, "outcome": outcome,
              "passed": complete, "expectedCount": expected_count, "completedCount": len(results),
              "counts": counts, "results": results}
    for path in (markdown_path, json_path):
        path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    def escape(value):
        return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")

    lines = ["# Workshop Validation Run", "", f"- Started: {started}",
             f"- Mode: {'dry run; no code executed' if dry_run else 'execution'}", f"- Outcome: **{outcome}**",
             "- " + " / ".join(f"{key}={value}" for key, value in counts.items()),
             "- SKIP and READY are not passes. Per-item logs and executed copies are private run artifacts.", "",
             "| Item | Modules | Status | Seconds | Reason |", "|---|---|---|---:|---|"]
    for result in results:
        lines.append("| " + " | ".join(escape(x) for x in (result["item"], ", ".join(result["modules"]),
                     result["status"], result["secs"], result["reason"])) + " |")
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    cli.add_argument("--areas", nargs="+", default=list(DEFAULT_AREAS))
    cli.add_argument("--modules", nargs="+")
    cli.add_argument("--modules-dir", type=Path)
    cli.add_argument("--mapping", type=Path)
    cli.add_argument("--readiness-json", type=Path)
    cli.add_argument("--readiness-max-age-hours", type=int, default=24)
    cli.add_argument("--kernel-name", default="agentic-ai-immersion")
    cli.add_argument("--timeout", type=int, default=900)
    cli.add_argument("--startup-timeout", type=int, default=180,
                     help="Notebook kernel startup bound in seconds, separate from cell execution")
    cli.add_argument("--run-directory", type=Path)
    cli.add_argument("--report-path", type=Path)
    cli.add_argument("--json-report-path", type=Path)
    cli.add_argument("--dry-run", action="store_true")
    cli.add_argument("--skip-hosted-tests", action="store_true")
    cli.add_argument("--skip-agentops", action="store_true")
    return cli


def main(argv=None):
    args = parser().parse_args(argv)
    root = args.repo_root.resolve()
    started = datetime.now(timezone.utc).isoformat()
    if not 1 <= args.timeout <= 86400 or not 1 <= args.startup_timeout <= 3600 or not 1 <= args.readiness_max_age_hours <= 720:
        print("Invalid timeout or readiness age bound", file=sys.stderr)
        return 2
    run_directory = (args.run_directory or root / ".validation-run" /
                     (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8])).resolve()
    markdown_path = (args.report_path or run_directory / "WORKSHOP-VALIDATION-REPORT.md").resolve()
    json_path = (args.json_report_path or run_directory / "WORKSHOP-VALIDATION-REPORT.json").resolve()
    try:
        modules, checks, requirements = load_catalog(root, args.modules_dir or root / "website/data/modules",
                                                    args.mapping or root / "website/data/readiness-mapping.json")
        readiness, readiness_note = load_readiness(args.readiness_json or root / ".readiness/readiness.json", checks,
                                                  args.dry_run, args.readiness_max_age_hours)
        items = discover(root, modules, args.areas, args.modules, args.skip_hosted_tests, args.skip_agentops)
        if not items:
            raise ValueError("Selection contains no executable or catalog items")
        source_paths = {repo_path(root, item["item"])[1] for item in items}
        if markdown_path == json_path or markdown_path in source_paths or json_path in source_paths:
            raise ValueError("Report paths must be distinct from source content and each other")
        for source in source_paths:
            if source.suffix == ".ipynb" and source.is_relative_to(run_directory / "notebooks"):
                raise ValueError("Run directory overlaps source notebooks")
        if (run_directory / "logs").exists() or (run_directory / "notebooks").exists():
            raise ValueError("Run directory already contains execution artifacts; choose a fresh directory")
        run_directory.mkdir(parents=True, exist_ok=True)
        results = []
        write_reports(results, run_directory, markdown_path, json_path, started, args.dry_run, len(items))
        for item in items:
            # Re-read just before each executable item: a batch must not reuse
            # earlier model evidence after .env or inherited role settings change.
            context = None if args.dry_run else model_policy.model_policy_context(model_policy.read_env(root / ".env"))
            result = plan_item(item, modules, requirements, readiness, readiness_note, context)
            if result["status"] == "READY" and not args.dry_run:
                result = execute_item(result, root, run_directory, args.kernel_name, args.timeout, args.startup_timeout)
            results.append(result)
            print(f"{result['status']:5} {result['item']}: {result['reason']}", flush=True)
            report = write_reports(results, run_directory, markdown_path, json_path, started, args.dry_run, len(items))
        print("Report counts: " + json.dumps(report["counts"], sort_keys=True), flush=True)
        if report["counts"]["FAIL"]:
            return 1
        return 0 if args.dry_run or report["passed"] else 3
    except (ValueError, TypeError, OSError, json.JSONDecodeError) as error:
        detail = str(error) if isinstance(error, ValueError) and not isinstance(error, json.JSONDecodeError) else "check input files and paths"
        print(f"Validation input error ({type(error).__name__}): {detail}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
