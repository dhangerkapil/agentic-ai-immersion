# One sandbox per synthetic claim

Open [`../1-sandboxed-execution.ipynb`](../1-sandboxed-execution.ipynb). The exercise
creates one sandbox from a **pre-existing, approved Python 3 snapshot**, validates
its deny-all egress configuration, computes a fictional insurance claim total,
tries one bounded HTTPS request, and deletes only sandboxes bearing this run's
unique labels. It does not invoke a model.

This is a preview. The CLI lifecycle comes from the
[public LAB722 source](https://github.com/microsoft/ignite26-LAB722/blob/ec4a7e09ccc8b47f5aea6f6e7a3b1ee45bf1fda7/src/reactor/sandboxes.py).
The source is verified; this workshop has **no live sandbox execution receipt**.
Missing prerequisites print `SKIP`, not `PASS`.

## Prerequisites

Use the sandbox preview onboarding instructions at [ACA Sandboxes](https://sandboxes.azure.com)
to obtain the `aca` CLI and a dedicated group with one available slot. Use a
Python 3 snapshot with `/usr/bin/python3` or `/usr/local/bin/python3`. Have its owner
confirm Entra authentication and access for the signed-in identity; never insert
tokens into the sandbox environment. Check `aca sandbox create --help`, `get
--help`, `exec --help`, `list --help`, and `delete --help` against this preview
before running it. A normal Foundry project does not supply a sandbox group.

Set these values in the ignored repo-root `.env`:

```dotenv
AZURE_SUBSCRIPTION_ID=<selected-workshop-subscription>
SANDBOX_RESOURCE_GROUP=<dedicated-workshop-resource-group>
SANDBOX_REGION=<supported-preview-region>
SANDBOX_GROUP_NAME=<approved-dedicated-group>
SANDBOX_SNAPSHOT_ID=<approved-python3-snapshot-guid>
```

The notebook loads `.env`, prints missing variable **names**, and runs the helper.
It never prints credentials. Group, snapshot, and capacity provisioning are
prerequisites, not operations performed by this notebook.

### Check the tenant before running a claim

Use the [ACA CLI authentication checks](https://github.com/microsoft/azure-container-apps/blob/6dc92fe7779252e9341b81bb7aa7bdd902e6e997/plugin/skills/aca-sandboxes/references/reference.md#auth)
in the same shell as the notebook. Replace the placeholders with your approved
workshop values. Keep the results private.

```sh
az account show --subscription "<subscription>" --query "{tenant:tenantId,active:isDefault}"
aca auth status --subscription "<subscription>"
aca doctor --subscription "<subscription>" --resource-group "<resource-group>" --region "<region>" --sandbox-group "<group>"
```

In the 2026-12-16 test, Azure Resource Manager created the group and its scoped
Data Owner assignment. The preview CLI listed public disks, then returned
`403 CheckAccess` when creating the first sandbox. Its caller tenant differed
from the subscription's home tenant. A successful sign-in or group lookup
alone cannot confirm permission to run a claim.

If you see this error, ask the group owner to confirm the signed-in identity,
tenant and [group permissions](https://github.com/microsoft/azure-container-apps/blob/6dc92fe7779252e9341b81bb7aa7bdd902e6e997/docs/early/sandboxes-overview.md).
Keep shared CLI defaults unchanged. Record the failed attempt, then skip the live
exercise until an approved session can use the group. The test removed the
temporary group and assignment before any snapshot or claim ran.

### Compare the deployment options

Suppose Fabrikam already operates a claims cluster. Compare the
[AKS Agent Sandbox and Pod Snapshot extensions](https://github.com/Azure/substrate-aks)
with the managed group used here. Who maintains the cluster, who approves the
snapshot, and what state may a new claim inherit? For a desktop alternative,
review [MXC](https://github.com/microsoft/mxc) and identify which operating
systems need separate validation. Record a decision and a test owner for each
option. This discussion installs no extensions and runs no desktop isolation test.

## What validation means

`PASS` requires the returned snapshot ID and exact run labels to match, policy
`defaultAction=Deny` and `trafficInspection=Full`, a correlated result totaling
20,000 cents, an unsuccessful HTTPS request to `https://example.com`, and an empty owned
inventory after deletion. The single connection test corroborates the configured
policy; it is not proof that every possible exfiltration route is blocked. A
network outage can also make that probe fail. The example uses trusted static
code; it does not certify arbitrary untrusted Python execution.

## Cleanup and cost

Cleanup runs even when creation loses its response or execution fails. Inventory
must be a complete array with exact matching project, creator, and run labels;
otherwise cleanup fails visibly. Never delete the group or an unrelated snapshot
to recover this exercise. Resolve any cleanup error by inspecting only the
returned run's labels in the sandbox portal. Keep the original error and cleanup
error together when both fail.

Budget one sandbox, at most ten minutes. For a 1-vCPU/2-GiB approved snapshot,
that is at most 10 vCPU-minutes and 20 GiB-minutes of execution, plus the group's
capacity and snapshot charges. Confirm the actual regional preview price before
provisioning; no USD price is asserted here. Group capacity can continue billing
after the sandbox is deleted. The infrastructure owner tears down any temporary
group/capacity/snapshot they created, after confirming no other module uses it.

See [source attribution and MIT notice](THIRD-PARTY-NOTICES.md).
