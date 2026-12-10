"""FR-APP-001 / NFR-SEC-001: scaffold serves synthetic data only."""

import pytest
from httpx import ASGITransport, AsyncClient

from backend.app.config import ApplicationSettings
from backend.app.main import create_app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=create_app(ApplicationSettings("test"))), base_url="http://localhost") as instance:
        yield instance


async def test_health_explicitly_reports_scaffold_limits(client):
    response = await client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["mode"] == "synthetic-demo"
    assert response.json()["authentication"] == "not-implemented"
    assert response.json()["engine_version"]
    assert response.headers["cache-control"] == "no-store"
    assert response.headers["x-content-type-options"] == "nosniff"


async def test_demo_catalog_has_separate_project_camera_scopes(client):
    response = await client.get("/api/v1/demo/catalog")
    assert response.status_code == 200
    catalog = response.json()
    assert catalog["mode"] == "synthetic-demo"
    projects = catalog["projects"]
    assert len(projects) == 2
    assert len({project["id"] for project in projects}) == 2
    camera_ids = {camera["id"] for project in projects for camera in project["cameras"]}
    assert len(camera_ids) == 4
    assert all(value.startswith("synthetic-") for value in camera_ids)
    assert "progress" not in response.text
    assert "storage" not in response.text


async def test_no_upload_processing_or_cdn_docs_routes_exist(client):
    for path in ("/docs", "/redoc", "/api/v1/imports", "/api/v1/jobs"):
        assert (await client.get(path)).status_code == 404
    assert (await client.post("/api/v1/demo/catalog", json={})).status_code == 405


async def test_host_and_cors_do_not_allow_arbitrary_sites(client):
    assert (await client.get("/api/v1/health", headers={"host": "untrusted.invalid"})).status_code == 400
    response = await client.get("/api/v1/health", headers={"origin": "https://untrusted.invalid"})
    assert "access-control-allow-origin" not in response.headers


def test_production_mode_is_rejected(monkeypatch):
    monkeypatch.setenv("BAUFORTSCHRITT_ENV", "production")
    with pytest.raises(ValueError, match="Only development and test"):
        create_app()
