"""One synthetic claim per ACA sandbox; no credentials enter the sandbox.

Lifecycle adapted from microsoft/ignite26-LAB722, MIT, copyright Microsoft:
https://github.com/microsoft/ignite26-LAB722/blob/ec4a7e09ccc8b47f5aea6f6e7a3b1ee45bf1fda7/src/reactor/sandboxes.py
See THIRD-PARTY-NOTICES.md. CLI preview compatibility must be checked locally.
"""
from __future__ import annotations

import base64
import json
import os
import shlex
import shutil
import subprocess
from uuid import UUID, uuid4

REQUIRED = ("AZURE_SUBSCRIPTION_ID", "SANDBOX_RESOURCE_GROUP", "SANDBOX_REGION",
            "SANDBOX_GROUP_NAME", "SANDBOX_SNAPSHOT_ID")


def prerequisites(environ=None):
    env = os.environ if environ is None else environ
    missing = [key for key in REQUIRED if not env.get(key)]
    if not shutil.which("aca"):
        missing.append("aca CLI (preview; obtain from the sandbox onboarding instructions)")
    return missing


class ClaimSandbox:
    """Bounded CLI transport and exact-run reconciliation after partial creation."""

    def __init__(self, environ=None, transport=None):
        env = os.environ if environ is None else environ
        self.snapshot = str(UUID(env["SANDBOX_SNAPSHOT_ID"]))
        self.scope = ["--subscription", str(UUID(env["AZURE_SUBSCRIPTION_ID"])),
                      "--resource-group", env["SANDBOX_RESOURCE_GROUP"],
                      "--region", env["SANDBOX_REGION"], "--group", env["SANDBOX_GROUP_NAME"]]
        self.transport = transport or self._native

    def _native(self, args):
        completed = subprocess.run(["aca", "sandbox", *args, *self.scope, "-o", "json"],
                                   text=True, capture_output=True, timeout=60, check=False)
        if completed.returncode:
            # Keep potentially identifying CLI diagnostics out of published receipts.
            raise RuntimeError(f"aca sandbox {args[0]} failed (exit {completed.returncode}); inspect locally")
        return json.loads(completed.stdout) if completed.stdout.strip() else None

    def _inventory(self, labels):
        selector = ",".join(f"{key}={value}" for key, value in labels.items())
        items = self.transport(["list", "--selector", selector])
        if not isinstance(items, list):
            raise ValueError("Expected complete sandbox inventory array; refusing ambiguous cleanup")
        for item in items:
            if not isinstance(item, dict) or any(item.get("labels", {}).get(k) != v for k, v in labels.items()):
                raise PermissionError("Inventory returned an item outside this exact run; refusing deletion")
            UUID(item["id"])
        return items

    def run(self):
        run_id = str(uuid4())
        labels = {"project": "agentic-ai-immersion", "createdBy": "agentbus", "run": run_id}
        selector = ",".join(f"{key}={value}" for key, value in labels.items())
        outcome, primary_error = None, None
        try:
            args = ["create", "--snapshot-id", self.snapshot, "--cpu", "1000m", "--memory", "2Gi",
                    "--egress-default", "Deny", "--traffic-inspection", "Full"]
            for key, value in labels.items():
                args += ["--label", f"{key}={value}"]
            self.transport(args)
            created = self.transport(["get", "--selector", selector])
            if any(created.get("labels", {}).get(k) != v for k, v in labels.items()):
                raise PermissionError("Sandbox ownership mismatch")
            sandbox_id = str(UUID(created["id"]))
            if created.get("sourcesRef", {}).get("snapshot", {}).get("id") != self.snapshot:
                raise PermissionError("Snapshot mismatch")
            policy = created.get("egressPolicy", {})
            if policy.get("defaultAction") != "Deny" or policy.get("trafficInspection") != "Full":
                raise PermissionError("Required deny-all egress policy was not applied")
            # Static exercise code: fixed synthetic amounts and a bounded HTTPS egress probe.
            # No model, local credentials, customer data, or arbitrary user code is sent.
            program = f'''import json, urllib.request, urllib.error
claim = {{"claim_id": "FICTIONAL-CLAIM-001", "items_cents": [12500, 7500]}}
egress_succeeded = False
try:
    with urllib.request.urlopen("https://example.com", timeout=8) as response:
        egress_succeeded = 200 <= response.status < 300
except (OSError, urllib.error.URLError):
    pass
print(json.dumps({{"run": {run_id!r}, "claim_id": claim["claim_id"],
 "total_cents": sum(claim["items_cents"]), "egress_succeeded": egress_succeeded}}))
'''
            encoded = base64.b64encode(program.encode()).decode()
            command = "env -i PATH=/usr/local/bin:/usr/bin:/bin python3 -I -c " + shlex.quote(
                f"import base64;exec(base64.b64decode({encoded!r}))")
            result = self.transport(["exec", "--id", sandbox_id, "-c", command])
            if (not isinstance(result, dict) or result.get("run") != run_id
                    or result.get("claim_id") != "FICTIONAL-CLAIM-001"
                    or result.get("total_cents") != 20000 or result.get("egress_succeeded") is not False):
                raise AssertionError("Claim calculation or bounded egress probe failed")
            outcome = {"status": "PASS", "scope": "live sandbox", "total_cents": 20000,
                       "policy_default": "Deny", "traffic_inspection": "Full",
                       "egress_succeeded": False}
        except BaseException as exc:
            primary_error = exc
        # Reconcile by unique labels even if create succeeded but its response was lost.
        try:
            for item in self._inventory(labels):
                self.transport(["delete", "--id", str(UUID(item["id"])), "--yes"])
            if self._inventory(labels):
                raise RuntimeError("Owned sandbox still exists after deletion")
        except BaseException as cleanup_error:
            if primary_error is not None:
                raise BaseExceptionGroup("Exercise and cleanup failed", [primary_error, cleanup_error])
            raise
        if primary_error is not None:
            raise primary_error
        outcome["cleanup"] = "owned inventory empty"
        return outcome


def run_if_ready():
    missing = prerequisites()
    if missing:
        return {"status": "SKIP", "scope": "live sandbox", "missing": missing,
                "cleanup": "nothing created"}
    return ClaimSandbox().run()


if __name__ == "__main__":
    print(json.dumps(run_if_ready(), indent=2))
