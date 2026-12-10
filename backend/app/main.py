"""Local application with synthetic defaults and explicit loopback operator access."""

from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from backend.app.api.routes import router
from backend.app.config import ApplicationSettings
from backend.app.config import load_operator_config
from backend.app.services.events import EventService
from backend.app.api.events import router as events_router
from baufortschritt.events.models import EventError


def create_app(settings: ApplicationSettings | None = None) -> FastAPI:
    application = FastAPI(
        title="Baufortschritt development API",
        version="0.1.0",
        docs_url=None,
        redoc_url=None,
        openapi_url="/api/v1/openapi.json",
    )
    application.state.settings = settings or ApplicationSettings.from_environment()
    local_config = application.state.settings.local_config
    application.state.events = EventService(load_operator_config(local_config)) if local_config else None
    application.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]"]
    )

    @application.middleware("http")
    async def response_headers(request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        if request.method == 'POST' and request.url.path.startswith('/api/v1/events/'):
            chunks, length = [], 0
            async for chunk in request.stream():
                length += len(chunk)
                if length > 16_384:
                    return JSONResponse({'detail': {'code': 'request_limit_exceeded'}}, status_code=413)
                chunks.append(chunk)
            # Starlette replays a cached request body to downstream validation.
            request._body = b''.join(chunks)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @application.exception_handler(EventError)
    async def event_error(_request, error):
        code = error.code
        status = 403 if code == 'scope_not_authorized' else 409 if code in {
            'review_revision_conflict', 'review_busy', 'result_already_exists', 'evidence_integrity_failed'} else 404 if code in {
            'analysis_unavailable', 'event_not_found', 'evidence_not_registered'} else 422
        return JSONResponse({'detail': {'code': code}}, status_code=status)

    application.include_router(router)
    application.include_router(events_router)
    return application


app = create_app()
