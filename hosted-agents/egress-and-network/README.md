# Payments egress probe: hosted agent with a network egress guardrail (module T5-06)

A minimal **Microsoft Foundry hosted agent** (Responses protocol) with one tool, `egress_probe(url)`, used to
show a **network egress guardrail**: an RAI policy with an `egressPolicy` allow-list that the agent version
references through `rai_config.rai_policy_name`. The agent code holds no allow-list; the platform's egress
proxy enforces it.

Walkthrough notebook: [`security-and-governance/7-hosted-agent-egress.ipynb`](../../security-and-governance/7-hosted-agent-egress.ipynb).
Workshop page: *T5-06 Egress and network* in the workshop guide.

## Files
- `main.py`: the agent (`FoundryChatClient` → `Agent` with `egress_probe` → `ResponsesHostServer`). The tool makes one
  HTTPS GET with certificate verification on, reading the runtime CA bundle from `SSL_CERT_FILE` (the hosted runtime
  inspects HTTPS and injects its proxy CA; never pin or copy it).
- `egress_check.py`: helpers the notebook uses: the policy body (`build_policy`), offline host-rule checks
  (`check_hosts`), read-back (`stored_rules`), the source ZIP, the `HostedAgentDefinition` with `RaiConfig`, the
  upload, and parsing of the tool results. `python egress_check.py` runs an offline self-test (no Azure calls).
- `requirements.in` / `requirements.txt`: byte-identical copies of the `benefits-advisor-responses` hashed lock
  (Linux, Python 3.13), so this folder adds no new dependency versions.
- `Dockerfile`: optional container route (the notebook deploys from source with a remote build instead).

## The policy

```jsonc
"egressPolicy": {
  "mode": "Audit",              // then "Enforced"
  "defaultAction": "Deny",
  "rules": [
    {"name": "allow-1", "ruleType": "Fqdn", "match": {"host": "www.ecb.europa.eu"},      "action": {"actionType": "Allow"}},
    {"name": "allow-2", "ruleType": "Fqdn", "match": {"host": "data-api.ecb.europa.eu"}, "action": {"actionType": "Allow"}},
    {"name": "allow-3", "ruleType": "Fqdn", "match": {"host": "www.federalreserve.gov"}, "action": {"actionType": "Allow"}}
  ]
}
```

It lives in `properties` of `Microsoft.CognitiveServices/accounts/raiPolicies/<name>` (API `2026-09-01`) next to the
required `contentFilters`. Hosts have no scheme, path or port. Platform foundational domains (model endpoint,
identity, telemetry) stay reachable automatically. In **Audit** mode a would-deny call goes through and is logged
to the project's Application Insights (`traces | where message == "Network egress decision"`); in **Enforced** mode
the proxy returns **HTTP 403**. Running sandboxes don't reload policy changes: deploy a new agent version after you
switch modes.

## Run it

Use the notebook: it creates a run-owned policy `aai-t506-<run>` and agent `aai-t506-payments-<run>`, probes in
both modes, and deletes both at the end. Local smoke of the tool only (no guardrail locally):

```bash
python -c "import sys; sys.path.insert(0, 'hosted-agents/egress-and-network'); import main; print(main.egress_probe('https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml'))"
```

## References
- [Add guardrails to a hosted agent (Learn)](https://learn.microsoft.com/azure/foundry/agents/how-to/add-hosted-agent-guardrails)
- [Deploy a hosted agent (Learn)](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent)
- [Egress control sample, foundry-samples](https://github.com/microsoft-foundry/foundry-samples/tree/main/samples/python/hosted-agents/agent-framework/responses/18-egress-control) (fuller scenarios; this probe is written for the workshop)
