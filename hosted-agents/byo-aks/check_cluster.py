"""Read-only subset of BYO AKS readiness; never provisions or changes kubeconfig.

Original workshop code. Requirements source: Azure/azure-dev (MIT), commit
0731af2666140468638c09fd2680a51f073c3aff, azure.ai.projects README.
This is not the azd preflight or a certification of deployment readiness.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess


def assess(cluster, pools):
    """Return PASS/FAIL/UNKNOWN for a deliberately small subset of requirements."""
    def check(value, predicate):
        return "UNKNOWN" if value is None else ("PASS" if predicate(value) else "FAIL")

    version = cluster.get("currentKubernetesVersion") or cluster.get("kubernetesVersion")
    network = cluster.get("networkProfile") or {}
    oidc = cluster.get("oidcIssuerProfile") or {}
    security = cluster.get("securityProfile") or {}
    results = {
        "standard_cluster": check((cluster.get("sku") or {}).get("name"), lambda x: x == "Base"),
        "kubernetes_1_31": check(version, lambda x: bool(re.match(r"^\d+\.\d+", x)) and
                                  tuple(map(int, x.split(".")[:2])) >= (1, 31)),
        "azure_cni": check(network.get("networkPlugin"), lambda x: x.lower() == "azure"),
        "overlay_or_pod_subnets": check(network.get("networkPluginMode"), lambda x: x.lower() == "overlay")
            if network.get("networkPluginMode", "").lower() == "overlay" else
            check(cluster.get("agentPoolProfiles"), lambda x: bool(x) and all(p.get("podSubnetID") for p in x)),
        "oidc": check(oidc.get("enabled"), lambda x: x is True and bool(oidc.get("issuerURL"))),
        "workload_identity": check((security.get("workloadIdentity") or {}).get("enabled"), lambda x: x is True),
        "network_policy": check(network.get("networkPolicy") or network.get("networkDataplane"),
                                lambda x: x.lower() in {"azure", "calico", "cilium"}),
        "system_pool": check(pools, lambda x: any(p.get("mode") == "System" for p in x)),
        "isolated_agent_pool": check(pools, lambda x: any(
            p.get("mode") == "User" and p.get("osSKU") == "AzureLinux"
            and p.get("workloadRuntime") == "KataVmIsolation" and (p.get("count") or 0) >= 1
            and p.get("nodeLabels", {}).get("agents.ai.azure.com/sandbox-node") == "true"
            and _image_ok(p.get("nodeImageVersion", "")) for p in x)),
    }
    return results


def _image_ok(value):
    match = re.match(r"^AKSAzureLinux-V3katagen2-(\d+)\.(\d+)\.(\d+)", value)
    return bool(match) and tuple(map(int, match.groups())) >= (202608, 14, 0)


def live():
    resource_id = os.getenv("AKS_CLUSTER_ID", "")
    if not resource_id or not shutil.which("az"):
        return {"status": "SKIP", "reason": "AKS_CLUSTER_ID or Azure CLI missing", "mutations": 0}
    match = re.fullmatch(r"/subscriptions/([\w-]+)/resourceGroups/([^/]+)/providers/Microsoft.ContainerService/managedClusters/([^/]+)",
                         resource_id, re.IGNORECASE)
    if not match:
        raise ValueError("AKS_CLUSTER_ID must be a complete managedClusters ARM ID")
    subscription, group, name = match.groups()
    if subscription.lower() != os.environ["AZURE_SUBSCRIPTION_ID"].lower():
        raise ValueError("Cluster is outside the explicitly selected subscription")

    def read(args):
        result = subprocess.run([shutil.which("az"), "aks", *args, "--subscription", subscription,
                                 "--resource-group", group, "--name", name,
                                 "--output", "json", "--only-show-errors"],
                                capture_output=True, text=True, timeout=60)
        if result.returncode:
            raise RuntimeError(f"Azure read failed (exit {result.returncode}); inspect CLI diagnostics locally")
        return json.loads(result.stdout)

    cluster = read(["show"])
    # nodepool list takes --cluster-name, not --name.
    result = subprocess.run([shutil.which("az"), "aks", "nodepool", "list", "--subscription", subscription,
                             "--resource-group", group, "--cluster-name", name,
                             "--output", "json", "--only-show-errors"],
                            capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise RuntimeError("AKS child-pool read failed; no complete readiness verdict")
    checks = assess(cluster, json.loads(result.stdout))
    return {"status": "INSPECTED", "checks": checks, "mutations": 0,
            "remaining": "azd preflight, identities/RBAC, subnet/storage, registration and runtime connectivity"}


if __name__ == "__main__":
    print(json.dumps(live(), indent=2))
