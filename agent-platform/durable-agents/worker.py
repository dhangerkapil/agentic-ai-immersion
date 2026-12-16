# Adapted from microsoft/agent-framework-durable-extension (MIT), commit
# ec5c712f2a1652bd513d531bdf706bee12d5e159, samples/07_single_agent_orchestration_hitl.
# Copyright (c) Microsoft. See THIRD-PARTY-NOTICES.md and LICENSE upstream.
"""Durable underwriting review. The model drafts; an external event decides."""
import asyncio
import os
import re
from datetime import timedelta

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_durabletask import DurableAIAgentOrchestrationContext, DurableAIAgentWorker
from azure.identity import AzureCliCredential
from azure.identity.aio import AzureCliCredential as AsyncAzureCliCredential, DefaultAzureCredential
from dotenv import find_dotenv, load_dotenv
from durabletask.azuremanaged.worker import DurableTaskSchedulerWorker
from durabletask.task import when_any
from pydantic import BaseModel, ConfigDict, Field, StrictBool

load_dotenv(find_dotenv())
AGENT_NAME = 'UnderwritingDraft'
APPROVAL_EVENT = 'CreditCommitteeDecision'


class Application(BaseModel):
    model_config = ConfigDict(extra='forbid')
    application_id: str = Field(pattern=r'^SYN-LOAN-[0-9]{4}$')
    requested_amount: int = Field(gt=0, le=100000)
    approval_timeout_seconds: int = Field(default=180, ge=10, le=300)


class Draft(BaseModel):
    application_id: str
    summary: str = Field(min_length=1, max_length=1500)
    missing_documents: list[str]


class CommitteeDecision(BaseModel):
    model_config = ConfigDict(extra='forbid')
    application_id: str
    approved: StrictBool
    reviewer: str = Field(pattern=r'^synthetic-reviewer-[0-9]+$')


def scheduler_settings():
    endpoint = os.environ['DTS_ENDPOINT']
    hub = os.environ['DTS_TASKHUB']
    if not re.fullmatch(r'aai-x6-[a-zA-Z0-9][a-zA-Z0-9-]{0,37}', hub):
        raise ValueError('DTS_TASKHUB must be an owned aai-x6- hub (max 45 characters).')
    local = endpoint in {'http://localhost:8080', 'http://127.0.0.1:8080'}
    if not local and not re.fullmatch(r'https://[a-zA-Z0-9.-]+\.durabletask\.io(?::443)?/?', endpoint):
        raise ValueError('Use the loopback emulator or a public Azure Durable Task Scheduler HTTPS endpoint.')
    endpoint = endpoint.rstrip('/')
    return dict(host_address=endpoint, taskhub=hub, secure_channel=not local,
                token_credential=None if local else AzureCliCredential(
                    tenant_id=os.getenv('AZURE_TENANT_ID', ''), process_timeout=90))


def underwriting_review(context, raw):
    """Generator replay is deterministic; the durable agent stores its model result."""
    application = Application.model_validate(raw)
    durable = DurableAIAgentOrchestrationContext(context)
    agent = durable.get_agent(AGENT_NAME)
    session = agent.create_session(session_id=context.instance_id)
    response = yield agent.run(
        messages=('Draft a short underwriting checklist for fictional Contoso Bank. '
                  'Data are synthetic. Never approve credit. Application: '+application.model_dump_json()),
        session=session, options={'response_format': Draft})
    draft = response.value
    if not isinstance(draft, Draft) or draft.application_id != application.application_id:
        raise ValueError('Draft is missing, malformed, or belongs to another application.')
    # Custom status contains synthetic data only; production status needs a data policy.
    context.set_custom_status({'stage': 'awaiting_committee', 'draft': draft.model_dump()})
    decision_task = context.wait_for_external_event(APPROVAL_EVENT)
    deadline = context.create_timer(context.current_utc_datetime + timedelta(seconds=application.approval_timeout_seconds))
    winner = yield when_any([decision_task, deadline])
    if winner != decision_task:
        context.set_custom_status({'stage': 'expired'})
        return {'application_id': application.application_id, 'decision': 'expired'}
    decision = CommitteeDecision.model_validate(decision_task.get_result())
    if decision.application_id != application.application_id:
        raise ValueError('Committee event is for a different application.')
    result = {'application_id': application.application_id,
              'decision': 'approved' if decision.approved else 'rejected',
              'reviewer': decision.reviewer}
    context.set_custom_status({'stage': 'complete'})
    return result  # No disbursement or external transaction is implemented.


async def main():
    model = os.getenv('AZURE_AI_MODEL_DEPLOYMENT_NAME', 'gpt-6.1-sol')
    if model != 'gpt-6.1-sol':
        raise ValueError('This validated workshop configuration uses gpt-6.1-sol.')
    # Match the scheduler identity on a local CLI run. Hosted workers may use
    # the default credential chain with their assigned managed identity.
    credential = (AsyncAzureCliCredential(tenant_id=os.getenv('AZURE_TENANT_ID', ''), process_timeout=90)
                  if os.getenv('AZURE_TOKEN_CREDENTIALS', '').lower() == 'azureclicredential'
                  else DefaultAzureCredential(process_timeout=90))
    async with credential as model_credential:
        chat = FoundryChatClient(project_endpoint=os.environ['FOUNDRY_PROJECT_ENDPOINT'],
                                 model=model, credential=model_credential)
        agent = Agent(client=chat, name=AGENT_NAME,
                      instructions='Draft only. Do not decide credit or invent customer facts.')
        settings = scheduler_settings()
        worker = DurableTaskSchedulerWorker(**settings)
        DurableAIAgentWorker(worker, deployment_mode='isolated_v2').add_agent(agent)
        worker.add_orchestrator(underwriting_review)
        try:
            worker.start()
            print('READY: underwriting worker; stop and restart this process while awaiting committee.', flush=True)
            while True:
                await asyncio.sleep(1)
        finally:
            worker.stop()
            if settings['token_credential']:
                settings['token_credential'].close()


if __name__ == '__main__':
    asyncio.run(main())
