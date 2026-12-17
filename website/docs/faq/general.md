---
title: General FAQ
sidebar_label: General
sidebar_position: 1
slug: /faq/general
---

# General FAQ

## Is this an official Microsoft workshop?

No. It is a community workshop under the MIT license. It is not an official Microsoft product.

## Where is my progress stored?

Only in your browser, in `localStorage` under the key `aai-progress-v1`. The site has no backend and sends no telemetry.
Use **Export JSON** in the [workshop tracker](/workshop) to keep a copy or move to another machine.

## Do I need API keys?

No. Every notebook signs in with Microsoft Entra ID (`az login`). The workshop never creates or uses API keys.

## Who is this workshop for?

Developers, architects and platform engineers who build agents on Microsoft Foundry. Read the
[delivery guide](/docs/workshop-guide/delivery-guide#ideal-cohort) for the ideal cohort and the
[attendee roles by track](/docs/workshop-guide/delivery-guide#roles).

## What do I need before day one?

An Azure subscription where you can create a Foundry project, the model deployments listed in the
[prerequisites checklist](/docs/workshop-guide/delivery-guide#prerequisites-and-permissions-checklist), Python and the Azure CLI
(or the dev container), and a signed-in `az login`. Finish the readiness pre-work one to two weeks before the workshop.

## How much does it cost?

The workshop is free. You pay for the Azure resources you use: model tokens, plus services such as Azure AI Search, storage and
Application Insights. Some of these bill by the hour whether or not anyone uses them, so cost depends on your region, pricing
tier, cohort size and how long the resources exist. Estimate it with the
[Azure pricing calculator](https://azure.microsoft.com/pricing/calculator/) before the event.

Every notebook runs a cleanup cell that deletes only the agents, conversations and other objects that run created. When you
finish, remove only what you created for the workshop, such as the workshop's Foundry project and its model deployments.
Delete a resource group only if it was created for the workshop and holds nothing else; a shared resource group can contain
other teams' workloads.

## Which region and models should I use?

Use a region that offers your model and feature. The workshop's primary Foundry account is in East US and uses the
basic agent setup with Microsoft-managed storage. All five GPT role keys in `.env.example` default to `gpt-6.1-sol`;
copy them to your ignored `.env`. The model floor is GPT 6.1 or later. Deployment names equal model names and code reads them from `.env`.
Use `text-embedding-3-large` for embeddings. Optional router tiers stay blank until distinct compliant deployments are
verified; a role name does not establish a lower price. Check [model and region availability](https://learn.microsoft.com/azure/ai-foundry/openai/concepts/models)
and the module's prerequisites before provisioning.

Claude lessons require Claude 5.5 or later, default `claude-sonnet-5-5`, with separate `CLAUDE_PROJECT_ENDPOINT` and
`CLAUDE_MODEL_DEPLOYMENT_NAME` settings. The workshop uses its existing Claude project separately from the primary GPT
project. Do not route lesson traffic to deployments serving another workload.

Known issue (2026-12-15): GPT 6.2 models can return empty output through the Foundry project Responses route
([azure-sdk-for-python #49169](https://github.com/Azure/azure-sdk-for-python/issues/49169)). Keep those deployments and
switch the defaults back only after a recorded live project-route probe returns nonempty output. Direct account inference
does not establish that the project route works. Some preview features need another region; module pages call this out.

## Is any real data used?

No. All sample data is synthetic. Never bring customer or personal data into the shared workshop environment. In the
[bring-your-own-use-case](/docs/workshop-guide/bring-your-own-use-case) track, use synthetic or approved data only.

## What do Preview and the status badges mean?

Each module page shows three separate things. The **status badge** (GA, Preview or Mixed) is the state of the product
features it uses; preview features can change before general availability. The **availability badge** (Available or Planned)
says whether the module's content exists yet. The **Last validated** date says when it last ran end to end; a known problem
is described next to the status badge. **Blocked**, like Done and Skipped, is only your own progress in the tracker, stored in
your browser. See
[What's new: Ignite 2026](/docs/workshop-guide/whats-new-ignite-2026) for current status notes.

## Can I work offline or at my own pace?

You can read the site and notebooks offline, but the notebooks call Azure services and need a network connection. Every module
stands alone with its own prerequisites, so you can work through tracks at your own pace.

## How do I report a problem?

Open an issue in the [GitHub repository](https://github.com/dhangerkapil/agentic-ai-immersion/issues) with the module ID (for
example `T1-01`), the error and your SDK versions. Don't include secrets or tenant details.
