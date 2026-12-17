# Agent binding adapted from microsoft/agent-framework-durable-extension (MIT),
# ec5c712f2a1652bd513d531bdf706bee12d5e159, azure_functions/08_mcp_server.
# Copyright (c) Microsoft. See THIRD-PARTY-NOTICES.md.
"""Claims MCP tools. Azure hosting REQUIRES Entra App Service Authentication."""
import json
import os

import azure.functions as func
from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_azurefunctions import AgentFunctionApp
from azure.identity.aio import DefaultAzureCredential
from dotenv import find_dotenv, load_dotenv

from claims import lookup_claim

load_dotenv(find_dotenv())
if os.getenv('WEBSITE_INSTANCE_ID') and os.getenv('WEBSITE_AUTH_ENABLED', '').lower() != 'true':
    raise RuntimeError('Enable required Microsoft Entra App Service Authentication before hosting in Azure.')
model = os.getenv('AZURE_AI_MODEL_DEPLOYMENT_NAME', 'gpt-6.1-sol')
if model != 'gpt-6.1-sol':
    raise ValueError('This workshop configuration uses the verified gpt-6.1-sol deployment.')
app = AgentFunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS, deployment_mode='isolated_v2',
                       enable_health_check=False, enable_http_endpoints=False)

agent = Agent(
    client=FoundryChatClient(project_endpoint=os.environ['FOUNDRY_PROJECT_ENDPOINT'],
                            model=model, credential=DefaultAzureCredential()),
    name='ClaimsChecklist', description='Draft a checklist for a synthetic insurance claim.',
    instructions='You assist fictional Fabrikam Insurance. Return a short document checklist. '
                 'Use only supplied synthetic data. Never authorize or imply a payout.')
app.add_agent(agent, enable_http_endpoint=False, enable_mcp_tool_trigger=True)


@app.mcp_tool_trigger(arg_name='context', tool_name='ClaimsStatus',
                     description='Read one synthetic Fabrikam Insurance claim; never changes it.',
                     tool_properties=json.dumps([{'propertyName': 'claim_id', 'propertyType': 'string',
                                                   'description': 'Use SYN-CLM-0042.',
                                                   'isRequired': True}]))
def claims_status(context: str) -> str:
    request = json.loads(context)
    args = request.get('arguments', {})
    if set(args) != {'claim_id'} or not isinstance(args['claim_id'], str):
        raise ValueError('Exactly one string claim_id is required.')
    return json.dumps(lookup_claim(args['claim_id']))
