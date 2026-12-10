from fastapi import APIRouter, Request

from baufortschritt import __version__
from backend.app.schemas.application import DemoCatalog, HealthResponse
from backend.app.services.demo_catalog import get_demo_catalog

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse)
async def health(request: Request) -> HealthResponse:
    svc = request.app.state.events
    return HealthResponse(engine_version=__version__, mode='local-operator' if svc and not svc.config.synthetic else 'synthetic-demo')


@router.get("/demo/catalog", response_model=DemoCatalog)
async def demo_catalog(request: Request) -> DemoCatalog:
    svc = request.app.state.events
    if svc and not svc.config.synthetic:
        from backend.app.api.events import local_request
        from backend.app.schemas.application import DemoProject, DemoCamera
        local_request(request)
        projects = {}
        for item in svc.config.archives:
            projects.setdefault(item.project_id, {})[item.camera_id] = item
        return DemoCatalog(mode='local-operator', projects=tuple(DemoProject(
            id=project, label_key='projectOne', display_name=project, cameras=tuple(DemoCamera(
                id=camera.camera_id, label_key='cameraOne', display_name=camera.camera_id,
                timezone=camera.timezone) for camera in cameras.values())) for project, cameras in projects.items()))
    return get_demo_catalog()
