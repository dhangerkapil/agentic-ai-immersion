"""Small lifecycle helpers for X5 tool notebooks; Entra authentication only.

API patterns adapted from the MIT-licensed Azure SDK samples (azure-ai-projects 2.12.0).
"""
from contextlib import contextmanager
import json
import os
import time
import uuid
from urllib.parse import urlparse
from urllib.request import urlopen

from azure.core.exceptions import ResourceNotFoundError
from azure.ai.projects.models import (
    AgentEndpointConfig, FixedRatioVersionSelectionRule, ProtocolConfiguration,
    ResponsesProtocolConfiguration, VersionSelector,
)

PROXY_MODELS = {"claude-opus-5-5", "claude-opus-5-5-dz", "claude-opus-5"}


def check_model(model):
    if not model:
        raise ValueError("A workshop model deployment must be configured.")
    if model.lower() in PROXY_MODELS:
        raise ValueError("This deployment is reserved for coordination and is not a workshop target.")
    return model


@contextmanager
def temporary_agent(project, definition, cleanup, prefix="aai-x5"):
    """Create and delete only a unique agent belonging to this invocation.

    The endpoint is configured for the exact version. No existing agent or
    endpoint is updated. Cleanup remains visible if request execution fails.
    """
    name = f"{prefix}-{uuid.uuid4().hex[:12]}"
    record = {"kind": "agent", "name": name, "created": False, "creation_attempted": False, "deleted": False}
    cleanup.append(record)
    # Establish ownership before a create call can succeed server-side and time out locally.
    try:
        project.agents.get(agent_name=name)
    except ResourceNotFoundError:
        pass
    else:
        raise RuntimeError("The generated name already exists; refusing to modify it.")
    try:
        record["creation_attempted"] = True
        agent = project.agents.create_version(
            agent_name=name, definition=definition,
            metadata={"project": "agentic-ai-immersion", "createdBy": "agentbus"},
        )
        record["created"] = True
        record["version"] = agent.version
        project.agents.update_details(
            agent_name=name,
            agent_endpoint=AgentEndpointConfig(
                version_selector=VersionSelector(version_selection_rules=[
                    FixedRatioVersionSelectionRule(agent_version=agent.version, traffic_percentage=100)
                ]),
                protocol_configuration=ProtocolConfiguration(responses=ResponsesProtocolConfiguration()),
            ),
        )
        with project.get_openai_client(agent_name=name) as client:
            yield agent, client
    finally:
        if record["creation_attempted"]:
            try:
                project.agents.delete(agent_name=name, force=True)
                record["cleanup_result"] = "deleted"
            except ResourceNotFoundError:
                record["cleanup_result"] = "already absent (404)"
            record["deleted"] = True
            print("Cleanup: this run's unique agent is absent (deleted or 404).")


class ClaimsSandbox:
    """Drive only a new CDP context containing one in-memory synthetic page.

    Uses the locked websockets package. It never attaches to an existing tab.
    All HTTP/file navigation in the created target is blocked. Browser shutdown
    is deliberately absent: close() disposes only the context created here.
    """
    width, height = 1024, 768

    def __init__(self, cdp_url, html):
        from websockets.sync.client import connect
        from urllib.parse import quote
        parsed = urlparse(cdp_url)
        if parsed.scheme != "http" or parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
            raise ValueError("Use a loopback CDP endpoint for a dedicated automation browser.")
        self.context = None
        self.session = None
        self.sequence = 0
        self.socket = None
        self.url = "data:text/html;charset=utf-8," + quote(html)
        try:
            with urlopen(cdp_url.rstrip("/") + "/json/version", timeout=10) as response:
                ws_url = json.load(response)["webSocketDebuggerUrl"]
            ws_parsed = urlparse(ws_url)
            if ws_parsed.scheme != "ws" or ws_parsed.hostname not in {"127.0.0.1", "localhost", "::1"}:
                raise ValueError("CDP returned a non-loopback debugger endpoint.")
            self.socket = connect(ws_url, open_timeout=10, max_size=8 * 1024 * 1024)
            self.context = self.call("Target.createBrowserContext", {"disposeOnDetach": True})["browserContextId"]
            target = self.call("Target.createTarget", {
                "url": "about:blank", "browserContextId": self.context,
                "width": self.width, "height": self.height,
            })["targetId"]
            self.session = self.call("Target.attachToTarget", {"targetId": target, "flatten": True})["sessionId"]
            self.call("Page.enable", page=True)
            self.call("Network.enable", page=True)
            self.call("Network.setBlockedURLs", {"urls": ["http://*", "https://*", "file://*", "ftp://*"]}, page=True)
            self.call("Emulation.setDeviceMetricsOverride", {
                "width": self.width, "height": self.height, "deviceScaleFactor": 1, "mobile": False,
            }, page=True)
            self.call("Page.navigate", {"url": self.url}, page=True)
            for _ in range(40):
                if self.evaluate("document.readyState") == "complete":
                    break
                time.sleep(0.05)
            else:
                raise TimeoutError("Synthetic claims page did not load.")
            self.assert_target()
        except BaseException:
            self.close()
            raise

    def call(self, method, params=None, page=False):
        self.sequence += 1
        message = {"id": self.sequence, "method": method, "params": params or {}}
        if page:
            message["sessionId"] = self.session
        self.socket.send(json.dumps(message))
        deadline = time.monotonic() + 15
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"CDP command timed out: {method}")
            response = json.loads(self.socket.recv(timeout=remaining))
            if response.get("id") != self.sequence:
                continue
            if "error" in response:
                raise RuntimeError(f"CDP {method} failed: {response['error'].get('message')}")
            return response.get("result", {})

    def evaluate(self, expression):
        result = self.call("Runtime.evaluate", {"expression": expression, "returnByValue": True}, page=True)
        if "exceptionDetails" in result:
            raise RuntimeError("Synthetic page evaluation failed.")
        return result["result"].get("value")

    def assert_target(self):
        if self.evaluate("location.href") != self.url:
            raise RuntimeError("Refusing to drive a page outside this run's synthetic target.")

    def screenshot(self):
        self.assert_target()
        data = self.call("Page.captureScreenshot", {"format": "png", "captureBeyondViewport": False}, page=True)["data"]
        return "data:image/png;base64," + data

    def apply(self, action):
        self.assert_target()
        kind = action.type
        if kind == "click":
            if getattr(action, "button", "left") not in {None, "left"}:
                raise ValueError("The fixture allows only left clicks.")
            x, y = action.x, action.y
            if not (0 <= x < self.width and 0 <= y < self.height):
                raise ValueError("Click falls outside the synthetic viewport.")
            for event in ("mousePressed", "mouseReleased"):
                self.call("Input.dispatchMouseEvent", {"type": event, "x": x, "y": y, "button": "left", "clickCount": 1}, page=True)
        elif kind == "type":
            if len(action.text) > 100:
                raise ValueError("Fixture input is limited to 100 characters.")
            self.call("Input.insertText", {"text": action.text}, page=True)
        elif kind in {"keypress", "key"}:
            keys = action.keys
            if len(keys) != 1:
                raise ValueError("Key combinations are not allowed in this fixture.")
            key = {"ENTER": "Enter", "RETURN": "Enter", "TAB": "Tab", "BACKSPACE": "Backspace"}.get(keys[0].upper())
            if key is None:
                raise ValueError("Only Enter, Tab and Backspace are supported.")
            for event in ("keyDown", "keyUp"):
                self.call("Input.dispatchKeyEvent", {"type": event, "key": key}, page=True)
        elif kind == "scroll":
            self.call("Input.dispatchMouseEvent", {
                "type": "mouseWheel", "x": min(max(action.x, 0), self.width-1),
                "y": min(max(action.y, 0), self.height-1),
                "deltaX": max(-500, min(500, getattr(action, "scroll_x", 0))),
                "deltaY": max(-500, min(500, getattr(action, "scroll_y", 0))),
            }, page=True)
        elif kind == "wait":
            time.sleep(0.2)
        elif kind != "screenshot":
            raise ValueError(f"Unsupported fixture action: {kind}")
        self.assert_target()

    def close(self):
        try:
            if self.context and self.socket:
                self.call("Target.disposeBrowserContext", {"browserContextId": self.context})
                self.context = None
        finally:
            if self.socket:
                self.socket.close()
                self.socket = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()
