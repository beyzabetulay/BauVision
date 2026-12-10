"""FR-EVT-007/008: local scoped construction-result API; no browser filesystem paths."""

from dataclasses import asdict
from ipaddress import ip_address
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.models import EventError, calendar_day


def local_request(request: Request):
    try:
        if request.client is None:
            raise ValueError()
        peer = ip_address(request.client.host)
        # Compose alone opts into one exact internal proxy peer. Never trust
        # client-supplied forwarding headers or an entire private network.
        trusted = request.app.state.settings.trusted_proxy_ip
        if not peer.is_loopback and str(peer) != trusted:
            raise ValueError()
        origin = request.headers.get('origin')
        if origin and urlparse(origin).hostname not in {'localhost', '127.0.0.1', '::1'}:
            raise ValueError()
        if request.headers.get('sec-fetch-site') == 'cross-site' or request.headers.get('forwarded') or request.headers.get('x-forwarded-for'):
            raise ValueError()
        if request.method not in {'GET', 'HEAD', 'OPTIONS'} and request.headers.get('x-baufortschritt-local') != '1':
            raise ValueError()
    except ValueError:
        raise HTTPException(403, detail={'code': 'local_operator_only'}) from None


router = APIRouter(prefix='/api/v1/events', dependencies=[Depends(local_request)])
scope = '/projects/{project_id}/cameras/{camera_id}'
run_path = scope+'/runs/{run_id}'


def service(request):
    value = request.app.state.events
    if value is None:
        raise HTTPException(503, detail={'code': 'event_results_not_configured'})
    return value


def identifiers(*values):
    try:
        for value in values:
            validate_identifier(value)
    except ValueError:
        raise HTTPException(400, detail={'code': 'invalid_identifier'}) from None


def load(request, project_id, camera_id, run_id):
    identifiers(project_id, camera_id, run_id)
    return service(request).load(project_id, camera_id, run_id)


@router.get('/configuration')
def configuration(request: Request):
    svc = service(request)
    return dict(mode='synthetic-demo' if svc.config.synthetic else 'local-operator',
                scopes=[{k: v for k, v in asdict(a).items() if k != 'root'} for a in svc.config.archives])


@router.get(scope+'/runs')
def runs(request: Request, project_id: str, camera_id: str):
    identifiers(project_id, camera_id)
    return {'runs': service(request).runs(project_id, camera_id)}


@router.get(run_path)
def run(request: Request, project_id: str, camera_id: str, run_id: str):
    return load(request, project_id, camera_id, run_id)


@router.get(run_path+'/daily')
def daily(request: Request, project_id: str, camera_id: str, run_id: str, start: str | None = None, end: str | None = None):
    start, end = calendar_day(start), calendar_day(end)
    if start and end and start > end:
        raise EventError('invalid_analysis_interval')
    return {'daily': [d for d in load(request, project_id, camera_id, run_id)['daily']
                      if (not start or d['day'] >= start) and (not end or d['day'] <= end)]}


@router.get(run_path+'/events')
def events(request: Request, project_id: str, camera_id: str, run_id: str):
    return {'events': load(request, project_id, camera_id, run_id)['events']}


@router.get(run_path+'/events/{event_id}')
def event(request: Request, project_id: str, camera_id: str, run_id: str, event_id: str):
    identifiers(event_id)
    result = load(request, project_id, camera_id, run_id)
    selected = next((e for e in result['events'] if e['event_id'] == event_id), None)
    if selected is None:
        raise HTTPException(404, detail={'code': 'event_not_found'})
    return {'event': selected, 'revision': result['revision'], 'observations': [o for o in result['observations']
             if o['image']['image_id'] in selected['evidence_images'] or o['observation_id'] in selected['unknown_observations']]}


@router.get(run_path+'/images/{image_id}')
def image(request: Request, project_id: str, camera_id: str, run_id: str, image_id: str):
    identifiers(image_id)
    result = load(request, project_id, camera_id, run_id)
    raw = service(request).evidence(result, image_id)
    media_type = 'image/png' if raw.startswith(b'\x89PNG\r\n\x1a\n') else 'image/jpeg' if raw.startswith(b'\xff\xd8') else None
    if media_type is None:
        raise EventError('unsupported_image_type')
    return Response(content=raw, media_type=media_type, headers={'Cross-Origin-Resource-Policy': 'same-origin'})


class ReviewBody(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    expected_revision: int = Field(ge=0)
    reviewer: str = Field(min_length=1, max_length=64)
    reason: str = Field(min_length=1, max_length=1024)
    action: str
    event_id: str | None = None
    confirmed_day: str | None = None
    event_type: str = 'MANUAL_OBSERVATION'
    description: str | None = Field(default=None, max_length=2000)
    evidence_images: list[str] = Field(default_factory=list, max_length=32)
    activity_start: str | None = None
    activity_end: str | None = None


@router.post(run_path+'/reviews')
def review(request: Request, project_id: str, camera_id: str, run_id: str, body: ReviewBody):
    identifiers(project_id, camera_id, run_id, body.reviewer)
    return service(request).review(project_id, camera_id, run_id, **body.model_dump())
