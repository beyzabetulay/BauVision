"""Bounded local HTTP smoke; run from the repository root, not via pytest."""

import os
import json
from pathlib import Path
import socket
import subprocess
import time
import tempfile

import httpx


def main() -> None:
    root = Path(__file__).resolve().parents[2]
    scratch = root / ".build-tmp"
    scratch.mkdir(exist_ok=True)
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    environment = dict(os.environ, PYTHONPATH=str(root / "src"), BAUFORTSCHRITT_ENV="test")
    demo = Path(tempfile.mkdtemp(prefix='events-smoke-', dir=scratch))/'demo'
    generation = subprocess.run([str(python), '-m', 'baufortschritt.events.cli', 'demo', '--output', str(demo)],
                                cwd=root, env=environment, capture_output=True, text=True, timeout=30, check=True)
    if json.loads(generation.stdout)['events'] != 1:
        raise RuntimeError('Synthetic processing pipeline failed')
    environment['BAUFORTSCHRITT_LOCAL_CONFIG'] = str(demo/'operator.local.toml')
    # Reserve distinct ephemeral loopback ports; never reuse an employee's server.
    with socket.socket() as api_socket, socket.socket() as web_socket:
        api_socket.bind(("127.0.0.1", 0))
        web_socket.bind(("127.0.0.1", 0))
        api_port = api_socket.getsockname()[1]
        web_port = web_socket.getsockname()[1]
    frontend_environment = dict(environment, BAUFORTSCHRITT_API_PORT=str(api_port))
    processes: list[subprocess.Popen] = []
    try:
        with (scratch / "backend-smoke.log").open("w") as backend_log, (scratch / "frontend-smoke.log").open("w") as frontend_log:
            processes.append(subprocess.Popen(
                [str(python), "-m", "uvicorn", "backend.app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
                cwd=root, env=environment, stdout=backend_log, stderr=subprocess.STDOUT,
            ))
            processes.append(subprocess.Popen(
                ["node", "node_modules/vite/bin/vite.js", "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"],
                cwd=root / "frontend", env=frontend_environment, stdout=frontend_log, stderr=subprocess.STDOUT,
            ))
            with httpx.Client(trust_env=False, timeout=1) as client:
                for _ in range(50):
                    if any(process.poll() is not None for process in processes):
                        raise RuntimeError("Local smoke server exited; inspect repository-local smoke logs")
                    try:
                        health = client.get(f"http://127.0.0.1:{api_port}/api/v1/health")
                        page = client.get(f"http://127.0.0.1:{web_port}/")
                        if health.status_code == 200 and page.status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.1)
                else:
                    raise RuntimeError("Local smoke server readiness timed out")
                catalog = client.get(f"http://127.0.0.1:{web_port}/api/v1/demo/catalog")
                if any(process.poll() is not None for process in processes):
                    raise RuntimeError("A smoke process exited during verification")
                if health.json().get("mode") != "synthetic-demo":
                    raise RuntimeError("Unexpected health response")
                if catalog.status_code != 200 or len(catalog.json().get("projects", [])) != 2:
                    raise RuntimeError("Synthetic catalog proxy failed")
                if "Baufortschritt" not in page.text or "/src/main.tsx" not in page.text:
                    raise RuntimeError("Frontend HTML failed")
                base = f'http://127.0.0.1:{web_port}/api/v1/events/projects/synthetic-project-a/cameras/synthetic-camera-a-1/runs'
                listing = client.get(base)
                if listing.status_code != 200 or listing.json()['runs'][0]['run_id'] != 'synthetic-demo':
                    raise RuntimeError('Generated analysis listing failed')
                run_url = base+'/synthetic-demo'
                run = client.get(run_url).json()
                event = run['events'][0]
                if run['observations'][0]['time']['hour'] is not None or event['interval_start'] != '2030-01-01' or event['interval_end'] != '2030-01-04':
                    raise RuntimeError('Daily precision or uncertainty semantics failed')
                evidence = client.get(run_url+'/images/'+event['evidence_images'][0])
                if evidence.status_code != 200 or not evidence.content.startswith(b'\x89PNG'):
                    raise RuntimeError('Registered image proxy failed')
                mutation = client.post(run_url+'/reviews', headers={'X-Baufortschritt-Local': '1'}, json={
                    'action': 'verify', 'expected_revision': 0, 'reviewer': 'synthetic-smoke',
                    'reason': 'Synthetic HTTP verification', 'event_id': event['event_id'], 'confirmed_day': '2030-01-04'})
                if mutation.status_code != 200 or mutation.json()['revision'] != 1:
                    raise RuntimeError('Persisted event review proxy failed')
                print('Local HTTP smoke: health, Vite HTML, catalog, actual synthetic pipeline, run/daily events, image evidence and persisted review PASS')
    finally:
        for process in processes:
            if process.poll() is None:
                process.terminate()
        for process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    main()
