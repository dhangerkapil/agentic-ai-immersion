// Module page and track page templates. Used by new-module.mjs; edit here to change the stub layout.
import {TIER_LABEL} from './data.mjs';

const REPO_BLOB = 'https://github.com/dhangerkapil/agentic-ai-immersion/blob/main';
const REPO_TREE = 'https://github.com/dhangerkapil/agentic-ai-immersion/tree/main';

const yamlString = (s) => JSON.stringify(String(s));

function assetLink(p) {
  const isNotebook = p.endsWith('.ipynb');
  return `[\`${p}\`](${isNotebook ? REPO_BLOB : REPO_TREE}/${p})`;
}

export function renderModulePage(mod, track) {
  const nn = Number(mod.id.split('-')[1]);
  const slug = mod.docPath.replace(/^\/docs/, '');
  const planned = mod.availability === 'planned';
  const assets = mod.notebooks.length
    ? mod.notebooks.map((p) => (planned ? `- \`${p}\` (planned)` : `- ${assetLink(p)}`)).join('\n')
    : '- No notebook: this module is a facilitator-led walkthrough.';
  const sources = mod.codeSources.length
    ? mod.codeSources.map((c) => `- [${c.label}](${c.url})`).join('\n')
    : '- To be added by the module owner.';
  const banner = planned
    ? `:::note[Planned module]\n\nThis module is planned for the Ignite 2026 upgrade. The page fills in when its notebook lands. Until then, use it to see what the module covers and what it needs.\n\n:::`
    : `:::info[Upgrade in progress]\n\nThis module exists in the repo and is being upgraded to the current SDKs. The steps below fill in when the upgrade is validated.\n\n:::`;
  return `---
id: ${mod.id}
title: ${yamlString(`${mod.id} · ${mod.title}`)}
sidebar_label: ${yamlString(`${mod.id} ${mod.title}`)}
sidebar_position: ${nn}
slug: ${slug}
description: ${yamlString(mod.fsiScenario)}
---

<ModuleHeader id="${mod.id}" />

${banner}

## Why it matters (FSI)

${mod.fsiScenario}.

<!-- Owner: explain the business reason in two or three plain sentences, with an inline citation for each factual claim. -->

## What you'll build

<!-- Owner: one short paragraph, plus one diagram from website/static/img/diagrams/ if it helps. -->

Repo assets:

${assets}

## Before you start

- Run the [readiness check](/docs/workshop-guide/foundations/t0-01) and fix any failed check listed under **Requires** above.
- Open the repo in the dev container or your local \`.venv\` with the \`agentic-ai-immersion\` kernel.
- Sign in with \`az login\`. The notebooks use Microsoft Entra ID only; no API keys.

<!-- Owner: list env vars, RBAC roles and model deployments this module needs. -->

## Steps

<!-- Owner: one numbered step per notebook section: "Open notebook X, run cells N-M", with the expected output. -->

## Validate

<!-- Owner: what success looks like, matching the notebook's Validate cell. -->

## Facilitator runbook

<!-- Owner: for every step say where to click, the exact prompt or cell to run, what happens behind the scenes,
     what to point at on screen, and what to say. See the facilitation guide for a worked example. -->

| Step | Where to click | Prompt or cell | Behind the scenes | Point at | Say |
|---|---|---|---|---|---|
| 1 | | | | | |

## Troubleshooting and cleanup

<!-- Owner: common errors and fixes; the Cleanup cell; cost and quota notes. -->

## Reference

${sources}
`;
}

export function renderTrackIndex(track) {
  return `---
title: ${yamlString(`${track.id} · ${track.name}`)}
sidebar_label: ${yamlString(`${track.id} ${track.name}`)}
slug: /workshop-guide/${track.slug}
description: ${yamlString(track.summary)}
---

# ${track.id} · ${track.name}

${track.summary}

<TrackSummary track="${track.id}" />

## Modules

<TrackModules track="${track.id}" />

:::tip[Track your progress]

Mark each module as you go in the [workshop tracker](/workshop?track=${track.id}). Your progress stays in this browser.

:::
`;
}

export function renderTrackCategory(track) {
  return {
    label: `${track.id} ${track.name}`,
    position: track.order + 10,
    collapsed: true,
  };
}

export {TIER_LABEL};
