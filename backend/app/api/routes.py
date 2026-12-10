from fastapi import APIRouter

from baufortschritt import __version__
from backend.app.schemas.application import DemoCatalog, HealthResponse
from backend.app.services.demo_catalog import get_demo_catalog

router = APIRouter(prefix="/api/v1")


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    return HealthResponse(engine_version=__version__)


@router.get("/demo/catalog", response_model=DemoCatalog)
async def demo_catalog() -> DemoCatalog:
    return get_demo_catalog()
