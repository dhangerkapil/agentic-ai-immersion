# Changelog

Notable changes to the Agentic AI Immersion workshop, newest first. The site's [version history](website/docs/workshop-guide/version-history.md) has the same list in short form, and each module page shows the date it was last validated.

## Ignite 2026 upgrade (2026-12, in progress on `ignite-2026-upgrade`)

### Added

- **Hub site and workshop guide** ([`website/`](website/)): a Plan page, a browser-only tracker with a report export, a delivery guide and a facilitation guide, an FAQ, and an [Ignite 2026 coverage](website/docs/workshop-guide/ignite-2026-coverage.mdx) map.
- **Nine tracks (T0–T8) with stable module IDs.** Each module has a JSON record in [`website/data/modules/`](website/data/modules/) (tier, status, level, time, prerequisites, notebooks, last validated date), and its page renders its header from that record. 56 modules are available and 11 are planned.
- **Readiness check**: [`scripts/Test-WorkshopReadiness.ps1`](scripts/Test-WorkshopReadiness.ps1) and the T0-01 notebook report, per module, which settings, roles and resources are missing (live, `-Offline` or `-Demo`).
- **New modules** for Ignite 2026 capabilities across knowledge and data, orchestration, evaluation, security and governance, shipping and operating, and models. See [What's new: Ignite 2026](website/docs/workshop-guide/whats-new-ignite-2026.md).
- **Scaffold and catalog tools** for contributors: `npm run new-module` and `npm run catalog` in `website/` (see [CONTRIBUTING.md](CONTRIBUTING.md)).

### Changed

- **SDKs:** `azure-ai-projects[voice]` 2.12.0, `agent-framework-core` 1.27.0, `agent-framework-foundry` 2.0.0, `azure-ai-evaluation` 1.18.12, `azure-identity` 1.27.1, in a hash-pinned `requirements.txt`. Python 3.13 in the dev container.
- **Models:** every chat and reasoning role is GPT 6.1 or later, or Claude 5.5 or later, read from `.env`. The interim default for all GPT roles is `gpt-6.1-sol`.
- **Authentication:** Entra ID only. `.env.example` no longer has API key settings; the readiness check flags a key if one is set.
- **`.env.example`** is grouped by section (identity, Foundry project, model roles, readiness, then one section per track), and lists every key the code reads.
- **README** is now a hub that points to the site and the guide, with a tracks table generated from the module records.
- **Prerequisites datasheet (v2)** updated for the current models, Python 3.13, the readiness check and the Foundry IQ role.

### Removed

- The phase-based learning path in the README (replaced by the tracks table and the guide).
- `.env.example` keys that no code reads: `AZURE_PROJECT_NAME`, `AZURE_SEARCH_INDEX_NAME`, `AZURE_AI_SEARCH_API_VERSION`, `SEARCH_AUTHENTICATION_METHOD`, `AZURE_OPENAI_API_KEY`, `AZURE_AI_SEARCH_API_KEY`.

### Known limitations

- **GPT 6.2 (2026-12-15):** GPT 6.2 Sol and Astra can return empty output through the Foundry project Responses route ([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)), so the defaults stay on `gpt-6.1-sol` until a project-route test returns output.
- **Planned modules:** 11 modules are listed in the guide as planned and have no lesson yet.
- **T4-04 simulation cleanup:** in the 2026-12-16 run, the service returned HTTP 409 when deleting two terminal data-generation job records, so that run is recorded as failed. The [module page](website/docs/workshop-guide/04-evaluate-observe-improve/T4-04.md) explains what to do.
- **Validation:** results per module, including skipped and preview-only modules, are in [WORKSHOP-VALIDATION-REPORT.md](WORKSHOP-VALIDATION-REPORT.md).
- **Do not install** `agent-framework` 1.26.1 or 1.26.2 ([GHSA-764m-3ppc-5m73](https://github.com/advisories/GHSA-764m-3ppc-5m73)).

## Earlier releases

| Date | Release | Changes |
|---|---|---|
| 2026-10 | Entra ID for search | Azure AI Search notebooks sign in with Microsoft Entra ID instead of keys; community fixes merged. |
| 2026-09 | Prerequisites datasheet | Added a prerequisites datasheet (PDF and generator scripts) and fixed the Windows dev container. |
| 2026-08 | Validation pass | Consolidated on `FOUNDRY_PROJECT_ENDPOINT`, documented the smallest model tier for the model router, and validated the Foundry notebooks and hosted agents end to end. |
| 2026-07 | Hosted agents and AgentOps | Added hosted agents, an AgentOps GitOps example and a validation runner; moved to the gpt-5.4 model series and Python 3.14 in the dev container. |
| 2026-05 | Workshop update | Added hosted agents with skills, web search, observability, the bring-your-own-use-case template and Copilot instructions. |
| 2026-04 | Bring your own use case | Added the BYOUC section and templates, and web grounding for financial research. |
| 2026-01 | First release | Azure AI Agents and Agent Framework notebooks for financial services scenarios. |
