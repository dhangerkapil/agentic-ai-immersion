# Adapted from microsoft/agent-framework-durable-extension (MIT), commit
# ec5c712f2a1652bd513d531bdf706bee12d5e159, samples/07_single_agent_orchestration_hitl.
# Copyright (c) Microsoft. See THIRD-PARTY-NOTICES.md.
"""Bounded CLI for owned synthetic underwriting instances. No automatic approval."""
import argparse
import json
import re
import uuid

from durabletask.azuremanaged.client import DurableTaskSchedulerClient
from worker import Application, CommitteeDecision, APPROVAL_EVENT, scheduler_settings


def owned(instance_id):
    if not re.fullmatch(r'aai-x6-[0-9a-f]{32}', instance_id):
        raise ValueError('Refusing to operate on an instance not created by this sample.')
    return instance_id


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['start', 'status', 'approve', 'reject', 'terminate', 'purge'])
    parser.add_argument('--instance')
    args = parser.parse_args()
    settings = scheduler_settings()
    client = DurableTaskSchedulerClient(**settings)
    try:
        if args.command == 'start':
            instance = 'aai-x6-'+uuid.uuid4().hex
            payload = Application(application_id='SYN-LOAN-0042', requested_amount=25000)
            client.schedule_new_orchestration('underwriting_review', instance_id=instance, input=payload.model_dump())
            print(json.dumps({'instance_id': instance, 'application_id': payload.application_id}))
            return
        instance = owned(args.instance or '')
        state = client.get_orchestration_state(instance_id=instance)
        if state is None:
            if args.command == 'purge':
                print('ALREADY ABSENT')
                return
            raise RuntimeError('Instance not found.')
        if args.command == 'status':
            print(json.dumps({'instance_id': instance, 'runtime_status': state.runtime_status.name,
                              'custom_status': state.serialized_custom_status, 'output': state.serialized_output}))
        elif args.command in {'approve', 'reject'}:
            status = json.loads(state.serialized_custom_status or '{}')
            if state.runtime_status.name != 'RUNNING' or status.get('stage') != 'awaiting_committee':
                raise RuntimeError('Only an instance awaiting committee can receive this decision.')
            event = CommitteeDecision(application_id='SYN-LOAN-0042', approved=args.command=='approve',
                                      reviewer='synthetic-reviewer-1')
            client.raise_orchestration_event(instance_id=instance, event_name=APPROVAL_EVENT, data=event.model_dump())
            completed = client.wait_for_orchestration_completion(instance_id=instance, timeout=60)
            if not completed or completed.runtime_status.name != 'COMPLETED':
                raise RuntimeError('Decision did not complete within 60 seconds.')
            result = json.loads(completed.serialized_output)
            assert result['application_id'] == 'SYN-LOAN-0042'
            assert result['decision'] == ('approved' if args.command=='approve' else 'rejected')
            print(json.dumps(result))
        elif args.command == 'terminate':
            if state.runtime_status.name not in {'COMPLETED', 'FAILED', 'TERMINATED'}:
                client.terminate_orchestration(instance_id=instance, output='Workshop cleanup')
                client.wait_for_orchestration_completion(instance_id=instance, timeout=30)
            print('TERMINAL')
        elif args.command == 'purge':
            if state.runtime_status.name not in {'COMPLETED', 'FAILED', 'TERMINATED'}:
                raise RuntimeError('Terminate an active instance before purging it.')
            client.purge_orchestration(instance_id=instance)
            assert client.get_orchestration_state(instance_id=instance) is None
            print('ORCHESTRATION PURGED; delete the owned task hub to remove agent entity/session state.')
    finally:
        if settings['token_credential']:
            settings['token_credential'].close()


if __name__ == '__main__':
    main()
