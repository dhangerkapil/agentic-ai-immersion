"""Real scheduler check: stop worker while awaiting review, restart, then decide.

Run only against an owned workshop task hub. The final hub deletion removes the
durable agent entity/session; purging orchestration history alone does not.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent


def command(*args):
    result = subprocess.run([sys.executable, str(HERE/'client.py'), *args], cwd=HERE,
                            capture_output=True, text=True, timeout=120)
    if result.returncode:
        raise RuntimeError('client '+args[0]+' failed: '+result.stderr[-1500:])
    return result.stdout.strip()


def stop(worker):
    if worker and worker.poll() is None:
        worker.terminate()  # Only this runner's own subprocess, never an AgentBus run.
        try:
            worker.wait(timeout=15)
        except subprocess.TimeoutExpired:
            worker.kill()
            worker.wait(timeout=10)


def validate(output):
    output.mkdir(parents=True, exist_ok=True)
    receipt = {'status': 'FAIL', 'scope': 'live scheduler and Foundry model', 'events': [],
               'cleanup': 'not_started'}
    worker = None
    instance = None
    first_error = None
    logs = []
    def start():
        log = (output/f'worker-{len(logs)+1}.log').open('w')
        logs.append(log)
        return subprocess.Popen([sys.executable, '-u', str(HERE/'worker.py')], cwd=HERE,
                                stdout=log, stderr=subprocess.STDOUT)
    try:
        worker = start()
        started = json.loads(command('start'))
        instance = started['instance_id']
        receipt['instance_id'] = instance
        (output/'receipt.json').write_text(json.dumps(receipt, indent=2))
        deadline = time.monotonic()+120
        while time.monotonic() < deadline:
            if worker.poll() is not None:
                raise RuntimeError('Worker exited; inspect its log.')
            state = json.loads(command('status', '--instance', instance))
            if state['runtime_status'] in {'FAILED', 'TERMINATED', 'COMPLETED'}:
                raise RuntimeError('Instance ended before review: '+state['runtime_status'])
            status = json.loads(state['custom_status'] or '{}')
            if status.get('stage') == 'awaiting_committee':
                break
            time.sleep(2)
        else:
            raise TimeoutError('Draft did not reach review within 120 seconds.')
        before = status['draft']
        assert before['application_id'] == 'SYN-LOAN-0042'
        receipt['events'].append('awaiting_committee')
        stop(worker)
        worker = None
        # Read from the scheduler with no worker running: process memory cannot supply this.
        persisted = json.loads(command('status', '--instance', instance))
        assert json.loads(persisted['custom_status'])['draft'] == before
        assert persisted['runtime_status'] == 'RUNNING'
        receipt['events'].append('draft_persisted_while_worker_stopped')
        worker = start()
        result = json.loads(command('approve', '--instance', instance))
        assert result == {'application_id': 'SYN-LOAN-0042', 'decision': 'approved',
                          'reviewer': 'synthetic-reviewer-1'}
        receipt['events'].append('same_instance_completed_after_worker_restart')
        receipt['status'] = 'PASS'
    except Exception as error:
        first_error = error
        receipt['error'] = type(error).__name__+': '+str(error)
        raise
    finally:
        try:
            if instance:
                command('terminate', '--instance', instance)
                command('purge', '--instance', instance)
                receipt['cleanup'] = 'orchestration_purged; agent_entity_pending_owned_taskhub_deletion'
            else:
                receipt['cleanup'] = 'start unconfirmed; check and delete the dedicated task hub'
        except Exception as cleanup_error:
            receipt['cleanup'] = 'FAILED: '+str(cleanup_error)
            receipt['status'] = 'FAIL'
            if first_error is None:
                raise
        finally:
            stop(worker)
            for log in logs:
                log.close()
            (output/'receipt.json').write_text(json.dumps(receipt, indent=2))
    return receipt


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--approve-synthetic', action='store_true', help='Explicitly send the synthetic committee approval.')
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    if not args.approve_synthetic:
        p.error('Supply --approve-synthetic for this synthetic test only.')
    print(json.dumps(validate(args.output)))
