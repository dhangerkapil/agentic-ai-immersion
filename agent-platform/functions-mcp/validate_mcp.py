"""Exercise the real MCP endpoint with a synthetic, read-only ClaimsStatus request."""
import asyncio
import json
import os
import re
from urllib.parse import urlsplit

import httpx2 as httpx
from azure.identity import AzureCliCredential
from dotenv import find_dotenv, load_dotenv
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


async def validate():
    load_dotenv(find_dotenv())
    endpoint = os.getenv('X6_FUNCTIONS_MCP_URL', '')
    if not endpoint:
        return {'status': 'SKIP', 'reason': 'X6_FUNCTIONS_MCP_URL is not configured.'}
    parsed = urlsplit(endpoint)
    local = parsed.hostname in {'127.0.0.1', 'localhost'} and parsed.scheme == 'http'
    if not local and parsed.scheme != 'https':
        raise ValueError('Use HTTPS outside the loopback development host.')
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError('The endpoint cannot contain credentials, keys, query or fragment.')
    headers = {}
    if not local:
        scope = os.environ['X6_FUNCTIONS_TOKEN_SCOPE']
        if not scope.startswith('api://') or not scope.endswith('/.default'):
            raise ValueError('Set the Entra audience scope api://<application-id>/.default.')
        with AzureCliCredential() as credential:
            resource_id = os.environ['X6_FUNCTIONS_RESOURCE_ID']
            match = re.fullmatch(r'/subscriptions/[0-9a-fA-F-]+/resourceGroups/[^/]+/providers/Microsoft.Web/sites/([a-zA-Z0-9-]+)', resource_id)
            if not match or parsed.hostname != match[1].lower()+'.azurewebsites.net':
                raise ValueError('MCP host must match the configured Function App ARM resource.')
            arm_token = credential.get_token('https://management.azure.com/.default').token
            # Inspect, never modify, required Entra authorization before sending a test request.
            async with httpx.AsyncClient(timeout=30, follow_redirects=False) as arm:
                response = await arm.get('https://management.azure.com'+resource_id+'/config/authsettingsV2',
                                         params={'api-version': '2024-04-01'},
                                         headers={'Authorization': 'Bearer '+arm_token})
            response.raise_for_status()
            auth = response.json()['properties']
            aad = auth.get('identityProviders', {}).get('azureActiveDirectory', {})
            policy = auth.get('globalValidation', {})
            if (auth.get('platform', {}).get('enabled') is not True
                    or policy.get('requireAuthentication') is not True
                    or policy.get('unauthenticatedClientAction') != 'Return401'
                    or policy.get('excludedPaths')
                    or aad.get('enabled') is not True
                    or scope != 'api://'+aad['registration']['clientId']+'/.default'):
                raise ValueError('Require Entra authentication and HTTP 401 for the entire Function App.')
            headers['Authorization'] = 'Bearer '+credential.get_token(scope).token
    async with httpx.AsyncClient(headers=headers, timeout=45, follow_redirects=False) as http:
        async with streamable_http_client(endpoint, http_client=http) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                listing = await session.list_tools()
                names = {t.name for t in listing.tools}
                assert {'ClaimsStatus', 'ClaimsChecklist'} <= names
                result = await session.call_tool('ClaimsStatus', {'claim_id': 'SYN-CLM-0042'})
                if result.is_error:
                    raise RuntimeError('MCP tool returned an error.')
                text = '\n'.join(c.text for c in result.content if c.type == 'text')
                value = json.loads(text)
                assert value['claim_id'] == 'SYN-CLM-0042'
                assert value['state'] == 'awaiting_documents'
                assert value['missing'] == ['repair_estimate']
                assert value['payout_authorized'] is False
                return {'status': 'PASS', 'scope': 'real MCP native tool; agent binding listed, not invoked',
                        'tools': sorted(names), 'claim_id': value['claim_id']}


if __name__ == '__main__':
    print(json.dumps(asyncio.run(asyncio.wait_for(validate(), timeout=90))))
