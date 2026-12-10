"""FR-EVT-007/008/009: generated results, scoped images and immutable reviews."""

import json
import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.config import ApplicationSettings, load_operator_config
from backend.app.main import create_app
from baufortschritt.events.demo import create_demo
from baufortschritt.events.models import EventError

pytestmark = pytest.mark.anyio
BASE = '/api/v1/events/projects/synthetic-project-a/cameras/synthetic-camera-a-1/runs'


@pytest.fixture
def anyio_backend():
    return 'asyncio'


@pytest.fixture
def demo(tmp_path):
    root = tmp_path/'demo'
    run = create_demo(root)
    return root, run


def app_for(root):
    return create_app(ApplicationSettings('test', root/'operator.local.toml'))


async def test_real_generated_data_retrieved_across_app_restart(demo):
    root, run = demo
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        assert (await client.get(BASE)).json()['runs'][0]['run_id'] == run['run_id']
        assert (await client.get(BASE+'/synthetic-demo/daily')).json()['daily'] == run['daily']
        events = (await client.get(BASE+'/synthetic-demo/events')).json()['events']
        event = events[0]
        details = await client.get(BASE+'/synthetic-demo/events/'+event['event_id'])
        assert details.json()['event']['interval_end'] == '2030-01-04'
        image_id = event['evidence_images'][0]
        response = await client.get(BASE+'/synthetic-demo/images/'+image_id)
        assert response.status_code == 200 and response.content.startswith(b'\x89PNG')
        assert response.headers['cross-origin-resource-policy'] == 'same-origin'
        assert str(root) not in details.text and 'frame_000' not in details.text
        review = dict(expected_revision=0, reviewer='synthetic-reviewer', reason='synthetic visual inspection',
                      action='verify', event_id=event['event_id'], confirmed_day='2030-01-04')
        assert (await client.post(BASE+'/synthetic-demo/reviews', json=review, headers={'X-Baufortschritt-Local': '1'})).status_code == 200
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        latest = (await client.get(BASE+'/synthetic-demo')).json()
        assert latest['events'][0]['verification_status'] == 'verified' and latest['revision'] == 1
        assert latest['observations'] == run['observations']
        stale = await client.post(BASE+'/synthetic-demo/reviews', json=review, headers={'X-Baufortschritt-Local': '1'})
        assert stale.status_code == 409


async def test_manual_observations_corrections_rejection_and_scope(demo):
    root, run = demo
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        base = dict(expected_revision=0, reviewer='operator', reason='synthetic operator record', action='manual',
                    event_type='WALLS_VISIBLE', description='Synthetic wall appearance', confirmed_day='2030-01-06')
        response = await client.post(BASE+'/synthetic-demo/reviews', json=base, headers={'X-Baufortschritt-Local': '1'})
        assert response.status_code == 200
        manual = response.json()['events'][-1]
        assert manual['origin'] == 'manual' and manual['detector_id'] is None
        correct = dict(expected_revision=1, reviewer='operator', reason='corrected explicit date', action='correct',
                       event_id=manual['event_id'], confirmed_day='2030-01-05')
        response = await client.post(BASE+'/synthetic-demo/reviews', json=correct, headers={'X-Baufortschritt-Local': '1'})
        assert response.json()['events'][-1]['confirmed_day'] == '2030-01-05'
        reject = dict(correct, expected_revision=2, action='reject', confirmed_day=None)
        response = await client.post(BASE+'/synthetic-demo/reviews', json=reject, headers={'X-Baufortschritt-Local': '1'})
        assert response.json()['events'][-1]['verification_status'] == 'rejected'
        assert len(response.json()['events'][-1]['history']) == 3
        assert (await client.get(BASE.replace('synthetic-project-a', 'synthetic-project-b')+'/synthetic-demo')).status_code == 403
        assert (await client.get(BASE.replace('synthetic-camera-a-1', 'synthetic-camera-a-2')+'/synthetic-demo')).status_code == 403
        assert (await client.get(BASE+'/synthetic-demo/events/unknown-event')).status_code == 404


async def test_path_traversal_unregistered_changed_images_and_unsafe_binding(demo):
    root, run = demo
    image_id = run['observations'][0]['image']['image_id']
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        assert (await client.get(BASE+'/synthetic-demo/images/not-registered')).status_code == 404
        assert (await client.get(BASE+'/synthetic-demo/images/%2E%2E%5Cprivate')).status_code == 400
        assert (await client.get(BASE+'/synthetic-demo/images/'+image_id+'?path=/etc/passwd')).status_code == 200
        image = root/'archive/images/frame_00000001.png'
        image.write_bytes(image.read_bytes()+b'synthetic-tampering')
        response = await client.get(BASE+'/synthetic-demo/images/'+image_id)
        assert response.status_code == 409 and str(root) not in response.text
        image.unlink()
        assert (await client.get(BASE+'/synthetic-demo/images/'+image_id)).status_code == 422


async def test_local_transport_origin_write_header_and_request_limits(demo):
    root, _ = demo
    application = app_for(root)
    async with AsyncClient(transport=ASGITransport(app=application), base_url='http://localhost') as client:
        assert (await client.get(BASE, headers={'Origin': 'https://untrusted.invalid'})).status_code == 403
        assert (await client.get(BASE, headers={'Sec-Fetch-Site': 'cross-site'})).status_code == 403
        assert (await client.get(BASE, headers={'Forwarded': 'for=192.0.2.1'})).status_code == 403
        assert (await client.post(BASE+'/synthetic-demo/reviews', json={})).status_code == 403
        assert (await client.post(BASE+'/synthetic-demo/reviews', content=b'x'*17000)).status_code == 413
    async with AsyncClient(transport=ASGITransport(app=application, client=('192.0.2.1', 42)), base_url='http://localhost') as client:
        assert (await client.get(BASE)).status_code == 403


async def test_unavailable_results_and_local_operator_catalog(demo):
    root, run = demo
    async with AsyncClient(transport=ASGITransport(app=create_app(ApplicationSettings('test'))), base_url='http://localhost') as client:
        assert (await client.get(BASE)).status_code == 503
    config = root/'operator.local.toml'
    config.write_text(config.read_text().replace('synthetic = true', 'synthetic = false'))
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        catalog = (await client.get('/api/v1/demo/catalog')).json()
        assert catalog['mode'] == 'local-operator' and len(catalog['projects']) == 1
        assert (await client.get('/api/v1/health')).json()['mode'] == 'local-operator'
    config.write_text(config.read_text().replace('acknowledge_local_private_data = true', 'acknowledge_local_private_data = false'))
    with pytest.raises(EventError, match='invalid_local_operator_configuration'):
        load_operator_config(config)


async def test_malformed_result_is_not_silently_substituted(demo):
    root, run = demo
    path = root/'results/runs/synthetic-demo/run.json'
    run['observations'][0]['image']['project_id'] = 'another-project'
    path.write_text(json.dumps({'schema_version': 1, 'payload': run, 'sha256': 'wrong'}))
    async with AsyncClient(transport=ASGITransport(app=app_for(root)), base_url='http://localhost') as client:
        response = await client.get(BASE)
        assert response.status_code == 422 and response.json()['detail']['code'] == 'malformed_or_incomplete_result'
