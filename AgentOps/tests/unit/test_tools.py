# Unit tests — no network. Validate the versioned artefacts, the validate script and the
# code-deploy / toolbox definitions.
import importlib.util
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_agent_config_valid():
    cfg = json.loads((ROOT / "src" / "agents" / "agent_config.json").read_text(encoding="utf-8"))
    assert cfg["name"]
    assert cfg["model"]
    assert cfg["protocol"] == "responses"


def test_prompts_present_and_nonempty():
    assert (ROOT / "src" / "prompts" / "system.txt").read_text(encoding="utf-8").strip()
    assert (ROOT / "src" / "prompts" / "instructions.txt").is_file()


def test_validate_agent_script_passes():
    result = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "validate_agent.py")],
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def _load_script(rel: str):
    spec = importlib.util.spec_from_file_location(Path(rel).stem, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_code_zip_is_deterministic_and_contains_entry_point():
    deploy = _load_script("scripts/deploy_agent.py")
    first, second = deploy.build_code_zip(), deploy.build_code_zip()
    assert first == second
    names = zipfile.ZipFile(io.BytesIO(first)).namelist()
    assert "requirements.txt" in names
    assert "src/agents/agent.py" in names
    assert "src/prompts/system.txt" in names
    assert not any("__pycache__" in n for n in names)


def test_hosted_definition_uses_code_deploy_and_protocol_2():
    deploy = _load_script("scripts/deploy_agent.py")
    definition = deploy.build_definition("gpt-test", "tools-test").as_dict()
    assert definition["kind"] == "hosted"
    assert definition["code_configuration"] == {
        "runtime": "python_3_13",
        "entry_point": ["python", "src/agents/agent.py"],
        "dependency_resolution": "remote_build",
    }
    assert definition["protocol_versions"] == [{"protocol": "responses", "version": "2.0.0"}]
    assert definition["environment_variables"]["TOOLBOX_NAME"] == "tools-test"
    assert "container_configuration" not in definition


def test_rollback_routes_all_traffic_to_one_version():
    deploy = _load_script("scripts/deploy_agent.py")
    rules = deploy.route_all_traffic("7").as_dict()["version_selector"]["version_selection_rules"]
    assert rules == [{"type": "FixedRatio", "agent_version": "7", "traffic_percentage": 100}]


def test_toolbox_uses_toolbox_tool_models():
    toolbox = _load_script("src/tools/toolbox_config.py")
    tools = [t.as_dict() for t in toolbox.toolbox_tools()]
    assert [(t["type"], t["name"]) for t in tools] == [("web_search", "web_search"), ("code_interpreter", "code_interpreter")]


class _FakeAgents:
    def __init__(self, statuses, routes=None):
        self.statuses = list(statuses)
        self.routes = routes or []
        self.created_code = None
        self.updated = []

    def create_version_from_code(self, agent_name, *, code, **_):
        self.created_code = code
        return type("Details", (), {"version": "3"})()

    def get_version(self, agent_name, agent_version):
        return {"status": self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]}

    def update_details(self, agent_name, agent_endpoint):
        self.updated.append(agent_endpoint)

    def get(self, agent_name):
        rules = [{"agent_version": v, "traffic_percentage": p} for v, p in self.routes]
        return type("A", (), {"as_dict": lambda self: {"agent_endpoint": {"version_selector": {"version_selection_rules": rules}}}})()


def _fake_client(agents):
    return type("Client", (), {"agents": agents})()


def test_deploy_uploads_named_zip_and_routes_only_after_active(monkeypatch):
    from azure.ai.projects._utils.utils import _normalize_multipart_file_entry

    deploy = _load_script("scripts/deploy_agent.py")
    monkeypatch.setattr(deploy.time, "sleep", lambda _: None)
    agents = _FakeAgents(["creating", "creating", "active"])
    assert deploy.deploy(_fake_client(agents), "concierge", "gpt-test", "") == "3"
    filename, _, content_type = _normalize_multipart_file_entry("code", agents.created_code, 0)
    assert filename == "concierge.zip" and content_type == "application/octet-stream"
    assert zipfile.ZipFile(agents.created_code).namelist()
    assert len(agents.updated) == 1


def test_deploy_failed_build_leaves_routing_untouched(monkeypatch):
    import pytest

    deploy = _load_script("scripts/deploy_agent.py")
    monkeypatch.setattr(deploy.time, "sleep", lambda _: None)
    agents = _FakeAgents(["creating", "failed"])
    with pytest.raises(RuntimeError, match="failed"):
        deploy.deploy(_fake_client(agents), "concierge", "gpt-test", "")
    assert agents.updated == []


def test_deploy_deleting_version_raises_without_routing(monkeypatch):
    import pytest

    deploy = _load_script("scripts/deploy_agent.py")
    monkeypatch.setattr(deploy.time, "sleep", lambda _: None)
    agents = _FakeAgents(["creating", "deleting"])
    with pytest.raises(RuntimeError, match="deleting"):
        deploy.deploy(_fake_client(agents), "concierge", "gpt-test", "")
    assert agents.updated == []


def test_wait_until_active_times_out(monkeypatch):
    import pytest

    deploy = _load_script("scripts/deploy_agent.py")
    monkeypatch.setattr(deploy.time, "sleep", lambda _: None)
    with pytest.raises(TimeoutError):
        deploy.wait_until_active(_fake_client(_FakeAgents(["creating"])), "concierge", "3", timeout_seconds=0)


def test_rollback_refuses_inactive_version():
    import pytest

    deploy = _load_script("scripts/deploy_agent.py")
    agents = _FakeAgents(["failed"])
    with pytest.raises(RuntimeError, match="Refusing rollback"):
        deploy.rollback(_fake_client(agents), "concierge", "2")
    assert agents.updated == []


def test_hosted_smoke_requires_routing_to_expected_version():
    import pytest

    deploy = _load_script("scripts/deploy_agent.py")
    client = _fake_client(_FakeAgents(["active"], routes=[("2", 100)]))
    with pytest.raises(RuntimeError, match="does not send 100%"):
        deploy.smoke(client, "concierge", "gpt-test", expected_version="3")
