"""NFR-DEP-001: real Docker HTTP/persistence check; never a pytest/mock substitute.

Run against the default synthetic Compose stack already started by the operator.
Explicitly creates one synthetic review, restarts both services and verifies hashes.
Refuses non-synthetic state, bind mounts, alternate Compose files or service sets.
"""

import json
import os
from pathlib import Path
import re
import subprocess
import time

import httpx

ROOT = Path(__file__).resolve().parents[2]
COMPOSE = ['docker', 'compose', '-f', str(ROOT/'compose.yaml'), '-p', 'baufortschritt']
BASE = 'http://127.0.0.1:5173'
RUN = '/api/v1/events/projects/synthetic-project-a/cameras/synthetic-camera-a-1/runs/synthetic-demo'


def command(*args):
    return subprocess.run(list(args), cwd=ROOT, capture_output=True, text=True, timeout=90, check=True).stdout


def services():
    ids = command(*COMPOSE, 'ps', '--all', '--quiet').splitlines()
    if len(ids) != 2:
        raise RuntimeError('Expected exactly the two default synthetic Compose services')
    return json.loads(command('docker', 'inspect', *ids))


def wait_healthy():
    for _ in range(90):
        containers = services()
        if all(c['State'].get('Health', {}).get('Status') == 'healthy' for c in containers):
            return containers
        if any(c['State']['Status'] in {'dead', 'exited'} for c in containers):
            raise RuntimeError('A Compose service exited')
        time.sleep(0.5)
    raise RuntimeError('Compose health readiness timed out')


def state_digest():
    code = '''import hashlib,json
from pathlib import Path
root=Path('/var/lib/baufortschritt/demo')
print(json.dumps({str(p.relative_to(root)):[hashlib.sha256(p.read_bytes()).hexdigest(),p.stat().st_mtime_ns]
 for p in root.rglob('*') if p.is_file()},sort_keys=True))'''
    return json.loads(command(*COMPOSE, 'exec', '-T', 'backend', 'python', '-c', code))


def main():
    if not __debug__:
        raise RuntimeError('Smoke safety assertions must remain enabled')
    if any(os.environ.get(key) for key in ('COMPOSE_FILE', 'COMPOSE_PROFILES', 'COMPOSE_PROJECT_NAME')):
        raise RuntimeError('Smoke requires explicit unmodified default Compose selection')
    containers = wait_healthy()
    for container in containers:
        assert not container['HostConfig']['Privileged']
        assert container['HostConfig']['ReadonlyRootfs']
        assert container['Config']['User'] not in {'', '0', 'root', '0:0'}
        assert 'ALL' in container['HostConfig']['CapDrop']
        assert all(mount['Type'] != 'bind' for mount in container['Mounts'])
        if container['Config']['Labels']['com.docker.compose.service'] == 'backend':
            assert not container['HostConfig']['PortBindings']
            environment = dict(item.split('=', 1) for item in container['Config']['Env'])
            assert environment['BAUFORTSCHRITT_CONTAINER_MODE'] == 'demo'
        else:
            assert container['HostConfig']['PortBindings'] == {'8080/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '5173'}]}
        internal = [json.loads(command('docker', 'network', 'inspect', network['NetworkID']))[0]['Internal']
                    for network in container['NetworkSettings']['Networks'].values()]
        assert sorted(internal) == ([True] if container['Config']['Labels']['com.docker.compose.service'] == 'backend'
                                    else [False, True])
    with httpx.Client(base_url=BASE, trust_env=False, timeout=5) as client:
        health = client.get('/api/v1/health'); health.raise_for_status()
        assert health.json()['mode'] == 'synthetic-demo'
        page = client.get('/'); page.raise_for_status()
        assert 'Baufortschritt' in page.text and '/src/main.tsx' not in page.text
        assets = re.findall(r'(?:src|href)="(/assets/[^\"]+)"', page.text)
        assert assets and all(client.get(asset).status_code == 200 for asset in assets)
        assert client.get('/healthz').status_code == 200
        assert len(client.get('/api/v1/demo/catalog').json()['projects']) == 2
        assert client.get(RUN.rsplit('/', 1)[0]).json()['runs'][0]['run_id'] == 'synthetic-demo'
        run = client.get(RUN).json()
        assert run['synthetic'] is True and run['state'] == 'completed'
        assert len(run['observations']) == 7 and len(run['events']) == 1
        assert client.get(RUN+'/daily').json()['daily'] == run['daily']
        assert client.get(RUN+'/events').json()['events'] == run['events']
        event = run['events'][0]
        assert event['event_type'] == 'CRANE_MAST_FIRST_VISIBLE'
        assert event['interval_start'] == '2030-01-01' and event['interval_end'] == '2030-01-04'
        assert run['observations'][0]['time']['hour'] is None
        assert run['observations'][2]['time']['hour'] == 14
        details = client.get(RUN+'/events/'+event['event_id']).json()
        assert details['event'] == event
        evidence = client.get(RUN+'/images/'+event['evidence_images'][0])
        assert evidence.status_code == 200 and evidence.content.startswith(b'\x89PNG')
        assert client.get(RUN, headers={'Origin': 'https://untrusted.invalid'}).status_code == 403
        assert client.post(RUN+'/reviews', json={}).status_code == 403
        assert client.get(RUN+'/images/%2E%2E%5Cprivate').status_code == 400
        assert client.get(RUN.replace('synthetic-project-a', 'synthetic-project-b')).status_code == 403
        reviewed = client.post(RUN+'/reviews', headers={'X-Baufortschritt-Local': '1'}, json={
            'action': 'verify', 'expected_revision': run['revision'], 'reviewer': 'synthetic-docker-smoke',
            'reason': 'Synthetic Docker persistence verification', 'event_id': event['event_id'],
            'confirmed_day': '2030-01-04'})
        reviewed.raise_for_status()
        revision = reviewed.json()['revision']
        before = state_digest()
        command(*COMPOSE, 'restart', 'backend', 'frontend')
        wait_healthy()
        assert state_digest() == before
        after = client.get(RUN); after.raise_for_status()
        assert after.json()['revision'] == revision
        assert after.json()['events'][0]['verification_status'] == 'verified'
        assert after.json()['events'][0]['confirmed_day'] == '2030-01-04'
        assert after.json()['observations'] == run['observations']
        assert client.get(RUN+'/images/'+event['evidence_images'][0]).content == evidence.content
    print(json.dumps(dict(result='PASS', services_healthy=2, observations=7, events=1,
                          revision=revision, persistent_files_unchanged=len(before),
                          host_binding='127.0.0.1:5173', browser_execution=False)))


if __name__ == '__main__':
    main()
