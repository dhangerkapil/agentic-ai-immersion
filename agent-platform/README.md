# Ship and operate an agent platform

These elective modules use synthetic financial-services scenarios. Open the [workshop guide](https://dhangerkapil.github.io/agentic-ai-immersion/docs/workshop-guide/ship-and-operate/) and run the repository readiness check first. **Local checks, a prerequisite SKIP, and a live service pass are different outcomes.** Each notebook reports its scope; missing preview resources do not prove a service is unavailable.

| Module | Start here | Runtime and live prerequisites |
|---|---|---|
| T6-06 · Sandboxed execution | [Notebook](1-sandboxed-execution.ipynb), [sandbox helper](sandboxes/README.md) | Root Python 3.13 environment; official ACA preview CLI, dedicated sandbox group and snapshot for live execution |
| T6-07 · Durable agents | [Notebook](2-durable-agents.ipynb), [worker and client](durable-agents/README.md) | **Isolated module runtime and hash lock**; dedicated durable scheduler/task hub, Foundry model and Entra access |
| T6-08 · Functions MCP and connectors | [Notebook](3-functions-mcp-and-connectors.ipynb), [Functions app](functions-mcp/README.md) | **Isolated module runtime and hash lock**; Functions host, identity-based backend, Entra-protected endpoint; connectors require a dedicated test connection |
| T6-09 · SRE Agent and ARM MCP | [Notebook](4-sre-agent-and-arm-mcp.ipynb), [read-only client](sre-arm/README.md) | Root environment; delegated ARM MCP consent and scoped Azure Reader access. Existing SRE Agent integrations are a separate optional exercise |

The durable extension requires `python-dateutil<3`; the root environment uses a different pin. Follow each module's isolated installation instructions instead of installing its optional dependencies into the root environment. The Functions durable extension includes an explicitly pinned release candidate, disclosed on its module page. Pinning does not make a preview feature generally available.

Load the ignored repository `.env`. Use Entra credentials, never API keys. All chat model names come from environment configuration: the current GPT default is `gpt-6.1-sol`. The [dated GPT 6.2 project-route issue](https://github.com/Azure/azure-sdk-for-python/issues/49169) must be resolved by a successful live probe before changing that default. The sandbox and read-only ARM query invoke no model.

For every live run, use dedicated workshop resources, record their exact identifiers privately, keep the smallest bounded runtime, and run cleanup even after errors. Never delete a shared resource group or a resource created by another run. Source and license references appear beside each adapted sample.

Related modules: [Teams and Microsoft 365](../m365-and-teams/README.md), [BYO AKS demo](../hosted-agents/byo-aks/README.md), and [hosted agents](../hosted-agents/README.md).
