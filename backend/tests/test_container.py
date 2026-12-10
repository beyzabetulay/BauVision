"""NFR-DEP-001 / NFR-SEC-001: persistent demo and explicit local proxy trust."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.config import ApplicationSettings
from backend.app.main import create_app
from backend.container import prepare_demo, settings_for_container
from baufortschritt.events.models import EventError
from baufortschritt.events.storage import ResultStore


def test_container_demo_preserves_results_cache_and_review(tmp_path):
    output = tmp_path / 'demo'
    config = prepare_demo(output)
    store = ResultStore(output / 'results')
    before = store.load('synthetic-demo')
    store.review('synthetic-demo', expected_revision=0, reviewer='synthetic-operator',
                 reason='Synthetic persistence check', action='verify',
                 event_id=before['events'][0]['event_id'], confirmed_day='2030-01-04')
    files = {path.relative_to(output): (path.read_bytes(), path.stat().st_mtime_ns)
             for path in output.rglob('*') if path.is_file()}
    assert prepare_demo(output) == config
    assert {path.relative_to(output): (path.read_bytes(), path.stat().st_mtime_ns)
            for path in output.rglob('*') if path.is_file()} == files
    assert store.load('synthetic-demo')['revision'] == 1


def test_incomplete_demo_is_never_replaced(tmp_path):
    output = tmp_path / 'demo'
    output.mkdir()
    original = output / 'existing-work'
    original.write_text('synthetic original')
    with pytest.raises(EventError):
        prepare_demo(output)
    assert original.read_text() == 'synthetic original'
    assert list(output.iterdir()) == [original]


def test_corrupt_persisted_demo_fails_without_regeneration(tmp_path):
    output = tmp_path / 'demo'
    prepare_demo(output)
    snapshot = output / 'results/runs/synthetic-demo/run.json'
    snapshot.write_text('{incomplete')
    with pytest.raises(EventError):
        prepare_demo(output)
    assert snapshot.read_text() == '{incomplete'


def test_container_modes_require_deliberate_configuration(monkeypatch, tmp_path):
    monkeypatch.delenv('BAUFORTSCHRITT_LOCAL_CONFIG', raising=False)
    monkeypatch.setenv('BAUFORTSCHRITT_STATE_ROOT', str(tmp_path))
    monkeypatch.setenv('BAUFORTSCHRITT_CONTAINER_MODE', 'operator')
    with pytest.raises(ValueError):
        settings_for_container()
    monkeypatch.setenv('BAUFORTSCHRITT_LOCAL_CONFIG', '/operator/operator.local.toml')
    assert settings_for_container().local_config == Path('/operator/operator.local.toml')
    monkeypatch.setenv('BAUFORTSCHRITT_CONTAINER_MODE', 'demo')
    with pytest.raises(ValueError):
        settings_for_container()
    monkeypatch.setenv('BAUFORTSCHRITT_CONTAINER_MODE', 'unexpected')
    with pytest.raises(ValueError):
        settings_for_container()


@pytest.mark.parametrize('address', ['0.0.0.0', '127.0.0.1', '8.8.8.8', '::1', '172.30.57.0/29',
                                     '192.0.2.1', '169.254.1.1', '240.1.1.1'])
def test_proxy_settings_reject_wildcard_loopback_public_and_network_values(address):
    with pytest.raises(ValueError):
        ApplicationSettings(trusted_proxy_ip=address)


def test_proxy_opt_in_from_environment(monkeypatch):
    monkeypatch.delenv('BAUFORTSCHRITT_LOCAL_CONFIG', raising=False)
    monkeypatch.setenv('BAUFORTSCHRITT_TRUSTED_PROXY_IP', '172.30.57.3')
    assert ApplicationSettings.from_environment().trusted_proxy_ip == '172.30.57.3'


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.mark.anyio
async def test_exact_proxy_preserves_origin_forwarding_and_write_guards(tmp_path):
    config = prepare_demo(tmp_path / 'demo')
    app = create_app(ApplicationSettings('test', config, '172.30.57.3'))
    path = '/api/v1/events/configuration'
    async with AsyncClient(transport=ASGITransport(app=app, client=('172.30.57.3', 42)),
                           base_url='http://localhost') as client:
        assert (await client.get(path)).status_code == 200
        for headers in [{'Origin': 'https://untrusted.invalid'}, {'Forwarded': 'for=127.0.0.1'},
                        {'X-Forwarded-For': '127.0.0.1'}, {'Sec-Fetch-Site': 'cross-site'}]:
            assert (await client.get(path, headers=headers)).status_code == 403
        reviews = '/api/v1/events/projects/synthetic-project-a/cameras/synthetic-camera-a-1/runs/synthetic-demo/reviews'
        assert (await client.post(reviews, json={})).status_code == 403
    for peer in ('172.30.57.4', '192.0.2.1'):
        async with AsyncClient(transport=ASGITransport(app=app, client=(peer, 42)),
                               base_url='http://localhost') as client:
            assert (await client.get(path)).status_code == 403
            assert (await client.get(path, headers={'X-Forwarded-For': '127.0.0.1'})).status_code == 403
