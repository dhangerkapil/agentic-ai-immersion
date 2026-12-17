# BYO AKS: claims-agent deployment review (Demo)

Fabrikam Insurance wants its claims agent on an insurer-operated cluster. This
demo reviews the boundary between Foundry's control plane and the cluster. It
**creates no cluster and deploys no agent**. There is no live AKS validation claim.

[The public azd project-provider documentation](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/cli/azd/extensions/azure.ai.projects/README.md#existing-aks-hosting)
requires an existing compatible cluster and creates a **new** Foundry account and
project for BYO AKS. Do not apply this example to convert the workshop's existing
Foundry account. This remains an alpha/preview feature; confirm
[registration](https://aka.ms/byoaks-foundry-registration) and the current
[hosting prerequisites](https://aka.ms/byo-aks-onboarding-prerequisites).

## Read-only exercise

1. Run `azd version` and `azd extension list --output json`. The source requires
   azd 1.37.0 or later and the Foundry Agents/Projects extensions. Installation
   alone does not prove enrollment.
2. Review [`azure.yaml.example`](azure.yaml.example). `agentHosting.clusterResourceId`
   selects an existing cluster. The file is a configuration excerpt, not a full
   deployed claims-agent application. Use the workshop's existing hosted claims
   agent sample when designing the application, retaining the environment-driven
   GPT default `gpt-6.1-sol`.
3. If the cluster owner provides an approved target, set `AZURE_SUBSCRIPTION_ID`
   and `AKS_CLUSTER_ID` in your shell. Run `python hosted-agents/byo-aks/check_cluster.py`
   from the repository root. The script performs only `az aks show` and
   `az aks nodepool list`, with explicit subscription arguments. It changes
   neither the cluster nor kubeconfig. No target produces `SKIP`.
4. Read every `PASS`, `FAIL`, and `UNKNOWN`. This script checks a subset: AKS Base,
   Kubernetes 1.31+, Azure CNI/Overlay or pod subnets, OIDC, workload identity,
   network policy, and a compatible system/isolated agent pool. It does not check
   identity grants, private subnet routing, storage, registration, capacity, or
   node readiness. Any unchecked requirement remains open.
5. Discuss the provisioning preview below. Running it is a separate infrastructure
   exercise: its ARM what-if can require deployment permissions and resolve
   new resources, despite not applying them. Do not run provisioning in this demo.

## Future infrastructure preview

In a separately approved deployment workspace, use the official azd flow. Put
the alpha flag in the **process** environment, not only `azd env set`:

```powershell
$env:AZD_ALPHA_ENABLE_AGENTS_BYO_AKS = 'true'
# After a complete project configuration and environment have been prepared:
azd provision --preview
```

Per the [provider source](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/cli/azd/extensions/azure.ai.projects/README.md#existing-aks-hosting),
this path checks cluster and child-pool prerequisites, identities and supporting
resources, then ARM what-if. `azd deploy --preview` alone does not provision the
project. Neither a local check nor a what-if proves the claims agent works.

The required agent User pool uses Azure Linux, KataVmIsolation, at least one node,
`agents.ai.azure.com/sandbox-node=true`, and a sufficiently recent
`AKSAzureLinux-V3katagen2-` image. Confirm the current exact requirements in the
linked source; an otherwise healthy AKS cluster may not satisfy them.

## Capacity discussion

Fabrikam expects a surge of claims after a storm. Ask the platform team whether
[AKS capacity and scheduling options](https://aka.ms/ai-infra-ignite26)
such as Kueue or a managed GPU pool would help with batch work. The demo only
checks the supplied cluster metadata. Record the workload that would justify
each addition, the owner of the queue and the monthly budget. Leave these
options unprovisioned. See the [sandbox comparison](../../agent-platform/sandboxes/README.md#compare-the-deployment-options)
for the separate question of isolating each claim.

## Cost, cleanup, and approval boundary

The demo incurs no new cloud-resource or model-call charges. Existing cluster
charges continue. A future deployment may add Foundry, storage, identities, role
assignments, and a registry; price the chosen region and node pools first. Keep
an explicit inventory and undo for every addition. Do not run `azd down` against
shared infrastructure or delete the supplied cluster to clean up this read-only
exercise. Delete no resources after this demo; unset any process-only flag you set.

## Attribution

The small YAML configuration excerpt is from Azure/azure-dev, commit
`0731af2666140468638c09fd2680a51f073c3aff`, MIT License, Copyright 2022 (c)
Microsoft Corporation. The full [license](https://github.com/Azure/azure-dev/blob/0731af2666140468638c09fd2680a51f073c3aff/LICENSE)
applies. `check_cluster.py` and the explanatory prose are original workshop code.
