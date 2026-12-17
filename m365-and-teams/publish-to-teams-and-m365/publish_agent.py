"""Publish one workshop-owned Activity agent using azure-ai-projects 2.12.

Original workshop code. API contract: Azure SDK for Python (MIT),
https://learn.microsoft.com/python/api/azure-ai-projects/azure.ai.projects.operations.agentsoperations
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re

from azure.ai.projects import AIProjectClient
from azure.identity import AzureCliCredential
from dotenv import find_dotenv, load_dotenv

ROOT = Path(__file__).resolve().parents[2]
RECEIPT = ROOT / '.validation-run' / 'T6-03-publication.json'


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def wire_value(field: object) -> str:
    """The SDK returns both str enums and plain strings for these fields."""
    value = getattr(field, 'value', field)
    return value.casefold() if isinstance(value, str) else ''


def is_current_model(value: str) -> bool:
    match = re.fullmatch(r'gpt-(\d+)\.(\d+)(?:-[a-z0-9]+)+', value)
    return bool(match and tuple(map(int, match.groups())) >= (6, 1))


def configuration() -> dict[str, str] | None:
    load_dotenv(find_dotenv())
    keys = ('FOUNDRY_PROJECT_ENDPOINT', 'AZURE_TENANT_ID', 'AZURE_AI_MODEL_DEPLOYMENT_NAME',
            'M365_AGENT_NAME', 'M365_AGENT_VERSION')
    missing = [key for key in keys if not os.getenv(key)]
    if missing:
        print('SKIP T6-03: configure ' + ', '.join(missing) + '; no publication attempted.')
        return None
    config = {key: os.environ[key] for key in keys}
    if not config['M365_AGENT_NAME'].startswith('aai-t603-'):
        raise ValueError('Use a newly created workshop Activity agent named aai-t603-<unique-suffix>.')
    if not is_current_model(config['AZURE_AI_MODEL_DEPLOYMENT_NAME']):
        raise ValueError('This exercise requires a GPT 6.1 or later deployment; interim default gpt-6.1-sol.')
    return config


def inspect_target(client: AIProjectClient, config: dict[str, str]):
    version = client.agents.get_version(config['M365_AGENT_NAME'], config['M365_AGENT_VERSION'])
    definition = version.definition
    if wire_value(definition.kind) != 'hosted':
        raise ValueError('Publication target must be a hosted Activity agent, not a prompt agent.')
    protocols = [(wire_value(p.protocol), p.version) for p in definition.protocol_versions or []]
    if ('activity', '2.0.0') not in protocols:
        raise ValueError('Target must declare Activity protocol 2.0.0. Responses/Invocations alone is insufficient.')
    deployed_model = (definition.environment_variables or {}).get('AZURE_AI_MODEL_DEPLOYMENT_NAME')
    if deployed_model != config['AZURE_AI_MODEL_DEPLOYMENT_NAME']:
        raise ValueError('Verify the Activity host model environment matches the current workshop deployment.')
    defaults = client.agents.get_microsoft365_publish_defaults(config['M365_AGENT_NAME'])
    return defaults


def check_unpublished(defaults) -> None:
    if defaults.title_id or defaults.teams_app_id:
        raise ValueError('Target already has a publication. Use a fresh workshop target; do not overwrite it.')


def publish(client: AIProjectClient, config: dict[str, str]) -> dict:
    defaults = inspect_target(client, config)
    check_unpublished(defaults)
    bot_id = os.getenv('M365_BOT_SERVICE_ARM_ID') or None
    if not bot_id and os.getenv('M365_API_BACKEND_CONFIRMED') != '1':
        raise ValueError('Configure the workshop Azure Bot ARM ID, or confirm this project uses the API backend.')
    if RECEIPT.exists() and json.loads(RECEIPT.read_text(encoding='utf-8')).get('status') != 'unpublished':
        raise ValueError('Resolve the previous publication receipt before starting another.')
    # Persist the intent before sending so a lost response still has a recovery path.
    receipt = {'module': 'T6-03', 'agent': config['M365_AGENT_NAME'],
               'version': config['M365_AGENT_VERSION'], 'endpointSha256': digest(config['FOUNDRY_PROJECT_ENDPOINT']),
               'scope': 'Shared', 'previouslyUnpublished': True, 'status': 'publication-attempted'}
    RECEIPT.parent.mkdir(parents=True, exist_ok=True)
    RECEIPT.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    try:
        result = client.agents.publish_to_microsoft365(
            config['M365_AGENT_NAME'], publish_scope='Shared',
            agent_display_name='Contoso Wealth Operations Workshop',
            bot_service_arm_id=bot_id, publish_as_autopilot=False,
            can_respond_without_mention=False,
            short_description='Synthetic wealth operations handoff assistant.',
            full_description='Prepares a review checklist from fictional cases. Never executes trades or contacts customers.',
        )
        if not result.title_id or not result.teams_app_id:
            raise RuntimeError('Service must return both publication identifiers.')
        receipt.update(status='published', titleSha256=digest(result.title_id), teamsAppSha256=digest(result.teams_app_id))
        RECEIPT.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
        return receipt
    except Exception:
        # Preserve the intent if the service response cannot prove ownership.
        try:
            cleanup(client, config)
        except Exception as cleanup_error:
            raise RuntimeError('Publication failed and cleanup is unverified; retain the local receipt and reconcile in the portal.') from cleanup_error
        raise


def cleanup(client: AIProjectClient, config: dict[str, str]) -> dict:
    if not RECEIPT.exists():
        return {'status': 'nothing-created', 'module': 'T6-03'}
    receipt = json.loads(RECEIPT.read_text(encoding='utf-8'))
    expected = {'module': 'T6-03', 'agent': config['M365_AGENT_NAME'], 'version': config['M365_AGENT_VERSION'],
                'endpointSha256': digest(config['FOUNDRY_PROJECT_ENDPOINT']), 'scope': 'Shared', 'previouslyUnpublished': True}
    if any(receipt.get(key) != value for key, value in expected.items()):
        raise ValueError('Receipt does not match this newly published workshop target.')
    if receipt.get('status') == 'unpublished':
        return receipt
    current = client.agents.get_microsoft365_publish_defaults(config['M365_AGENT_NAME'])
    if current.title_id or current.teams_app_id:
        if wire_value(current.app_publish_scope) != 'shared':
            raise ValueError('Publication scope changed; stop and reconcile with its administrator.')
        if (receipt.get('status') != 'published'
            or digest(current.title_id or '') != receipt.get('titleSha256')
            or digest(current.teams_app_id or '') != receipt.get('teamsAppSha256')
        ):
            raise ValueError('Publication identity is unverified. Reconcile the receipt before removal.')
        client.agents.unpublish_from_microsoft365(config['M365_AGENT_NAME'])
    current = client.agents.get_microsoft365_publish_defaults(config['M365_AGENT_NAME'])
    if current.title_id or current.teams_app_id:
        raise RuntimeError('Publication still exists after cleanup.')
    receipt['status'] = 'unpublished'
    RECEIPT.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    return receipt


def main(action: str = 'inspect') -> dict:
    config = configuration()
    if config is None:
        return {'status': 'SKIP', 'module': 'T6-03', 'reason': 'missing configuration'}
    with AzureCliCredential(tenant_id=config['AZURE_TENANT_ID']) as credential:
        with AIProjectClient(endpoint=config['FOUNDRY_PROJECT_ENDPOINT'], credential=credential) as client:
            if action == 'inspect':
                defaults = inspect_target(client, config)
                return {'status': 'READ_ONLY_OK', 'module': 'T6-03',
                        'alreadyPublished': bool(defaults.title_id or defaults.teams_app_id),
                        'note': 'SDK access does not prove tenant license, consent or user access.'}
            if action == 'publish':
                return publish(client, config)
            if action == 'cleanup':
                return cleanup(client, config)
            raise ValueError('Unknown action')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('inspect','publish','cleanup'), nargs='?', default='inspect')
    print(json.dumps(main(parser.parse_args().action), indent=2))
