---
title: Facilitation guide
sidebar_label: Facilitation guide
sidebar_position: 3
slug: /workshop-guide/facilitation
description: The facilitator runbook standard used on every module page, one complete worked example, and per-track discussion prompts.
---

# Facilitation guide

Every module page has a **Facilitator runbook**. This page explains the standard those runbooks follow, shows one complete
example, and gives discussion prompts for each track. Read it before you facilitate for the first time.

## The runbook standard

For every step, a runbook answers five questions:

| Column | What it answers | Why it matters |
|---|---|---|
| **Where to click** | The exact file, cell or portal blade to open | Attendees lose minutes looking for the right place. |
| **Prompt or cell** | The exact prompt to type or cell to run | Everyone runs the same thing, so results are comparable. |
| **Behind the scenes** | Which API is called and what the service does | Attendees learn how it works, not only that it works. |
| **Point at** | The output, trace or portal view to show on screen | It focuses the room on the evidence. |
| **Say** | One or two sentences, in plain language | It connects the step to the business reason. |

Rules that apply to every runbook:

- Reference notebook **sections by their heading** as well as by number, because cell numbers move when a notebook changes.
- Prefer the notebook to the portal. Use the portal only to show what the code created.
- Name the fictional company and the synthetic data the step uses. Never use real customer data.
- Say when something is **preview**, using the badge at the top of the module page.
- End with the **Validate** cell and the **Cleanup** cell. A module is not done until both have run.

## Worked example: T1-01 Basics

This is the complete runbook for [T1-01 Basics](/docs/workshop-guide/build-agents-and-tools/t1-01), which uses
`azure-ai-agents/1-basics.ipynb`. The scenario is a financial services advisor at Contoso Bank that answers general banking
questions with a disclaimer. Cell numbers below refer to the notebook's sections in order.

The steps below match the notebook as checked on 2026-12-14, which calls `responses.create(...)` with an `agent_reference`.
The notebook is planned to move to the agent-bound client, `project_client.get_openai_client(agent_name=...)`. If the
notebook's headings or calls differ from this table, follow the notebook and the runbook on the
[T1-01 module page](/docs/workshop-guide/build-agents-and-tools/t1-01); the five-column standard stays the same.

| Step | Where to click | Prompt or cell | Behind the scenes | Point at | Say |
|---|---|---|---|---|---|
| 1 | Terminal in the dev container | `az login --use-device-code`, then `az account show` | The Azure CLI stores an Entra ID token. The notebook's `AzureCliCredential` reuses it; no keys exist anywhere. | The subscription name and tenant in `az account show` (blur the IDs if you share your screen). | "Everything today signs in with your own identity. That is what your auditors will ask for first." |
| 2 | `1-basics.ipynb`, section **1. Initial Setup** | Run the setup cell | `load_dotenv(find_dotenv())` reads the repo-root `.env`; `AIProjectClient` is created for the project endpoint. | The printed project endpoint and "Successfully initialized AIProjectClient". | "One client, one endpoint. Agents, evaluations and connections all hang off this project." |
| 3 | Section **2. Creating our Financial Services Advisor Agent** | Run the cell that calls `create_financial_advisor_agent()` | `agents.create_version(...)` stores a versioned prompt agent with its instructions and model in the project. No conversation exists yet. | The returned agent name and version. Optionally open the agent in the Foundry portal. | "An agent is a versioned definition: model, instructions, tools. Versions let you roll forward and back, like code." |
| 4 | Section **3. Managing Financial Service Conversations** | Run the cell that starts the conversation | `conversations.create()` on the OpenAI-compatible client creates an empty server-side conversation that can hold messages. The tests below don't use it; the cleanup cell deletes it. | The conversation ID. | "A conversation is where the service keeps history for you. We create one here so you can see it; the next tests send one question at a time." |
| 5 | Section **4. Asking Banking & Financial Questions**, then **Example Financial Services Queries** | Run the chat helper, then the test cell (checking vs savings, mortgage advice, credit score, savings basics) | Each question is a separate `responses.create(...)` call with an `agent_reference` to the agent and no conversation, so each answer stands alone; the model answers under the agent's instructions. | The disclaimer at the end of each answer. | "The disclaimer is in the instructions, not in the code. Change the policy, publish a new version, and every channel gets it." |
| 6 | Section **5. Final Test: Complex Financial Question** | Run the cell (it defines `chat_with_context`, then asks one detailed home-buying question) | The final question goes through the same single-turn helper as step 5. `chat_with_context` shows how to pass `conversation=<id>` to `responses.create(...)` for multi-turn context, but this cell does not call it. | How the agent handles a question with many facts, and the `conversation=` argument in `chat_with_context`. | "One detailed question, one grounded answer under the same instructions. To remember earlier turns, you pass the conversation ID, as `chat_with_context` shows; T2-04 covers memory across sessions." |
| 7 | Validate | Check that each test printed an answer with a disclaimer and no error | — | The test outputs. | "If you see the disclaimer, the agent followed its instructions. That is our pass bar for this module." |
| 8 | Section **5. Cleanup** | Run the cleanup cell | Deletes only this run's conversation and agent version. | The deletion messages. | "Clean up what you create. In a shared project, leftovers cost money and confuse the next person." |

**Discussion (5 minutes):** "Where would a disclaimer like this live in your bank today: in the UI, the model prompt, or a
policy engine? Who owns the wording?" The scribe records the answer and the owner.

## Locate, discuss, agree an owner

Every track ends with a short discussion. Use the same three moves each time, adapted from the facilitator notes in the
public [Zero Trust Workshop](https://github.com/microsoft/zerotrustassessment) (MIT):

1. **Locate.** Find the capability in the attendee's own environment or process. "Where does this happen in your team today?"
2. **Discuss.** Talk about the current state, the gaps and the prerequisites. "What would stop you running this next month?"
3. **Agree an owner.** Agree one next action with one accountable owner, and write it as a `First:`, `Then:` or `Next:` line in
   the tracker notes so it appears in the roadmap.

## Per-track facilitator notes

| Track | Open with | Discussion prompts | Watch for |
|---|---|---|---|
| **T0 Foundations** | "Most day-one problems are permissions, not code." | Who can create role assignments in your subscription? How long does an access request take? | Role propagation (5 to 15 minutes); wrong tenant in `az login`. |
| **T1 Build agents and tools** | "An agent is a model, instructions and tools, under one identity." | Which tools would your first agent need? Which systems have an API and which need MCP or a browser? | Attendees racing ahead and skipping cleanup. |
| **T2 Knowledge, memory and context** | "Grounding decides whether an answer is citable." | Which documents can an agent cite? What must it never remember about a client? | Index creation time; embedding deployment names. |
| **T3 Orchestrate and connect** | "Split work across agents only when one agent cannot own it." | Where is a human approval required in your process? Which agents would another team own? | Preview APIs; workflow agents still need preview flags. |
| **T4 Evaluate, observe and improve** | "No evaluation, no sign-off." | What would your model risk team need to see before approval? Which metric is your release gate? | Evaluation quota and run time; telemetry delay. |
| **T5 Secure and govern** | "Assume the prompt is hostile." | Which actions need a limit or an approver? Who reviews agent identities and tool access? | Electives needing admin consent or extra licences. |
| **T6 Ship and operate** | "Production is a deployment pipeline with gates, not a notebook." | Where do evaluations sit in your CI/CD? Who pays for tokens, and how is it charged back? | Hosted-agent roles (Project Manager to deploy); container startup errors. |
| **T7 Models and multimodal** | "Pick the cheapest model that passes your evaluation." | Which tasks could use a smaller model? Which need voice or documents? | Regional model availability and quota. |
| **T8 Bring your own use case** | "Leave with a plan you own." | What is First, Then and Next? Who owns each item, and by when? | Roadmap items without an owner. |

## Running the room

- **Start on time** and keep the agenda visible. Use the time estimate on each module page.
- **Pair attendees** when someone's environment fails, and let the proctor fix it in parallel.
- **Show, then do.** Demonstrate the first step, then let attendees run the rest at their own pace.
- **Stop for the discussion** even when people want to keep coding. The roadmap depends on it.
- **Close every module** with Validate and Cleanup, and ask attendees to update the tracker.
