"""Application settings, separate from camera profiles and deployment secrets."""

from dataclasses import dataclass
import os
from pathlib import Path
import tomllib
from ipaddress import ip_address, ip_network

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.models import EventError
from baufortschritt.timestamps.validation.slots import camera_zone
from baufortschritt.core.config import _validate_timezone


@dataclass(frozen=True)
class ApplicationSettings:
    environment: str = "development"
    local_config: Path | None = None
    trusted_proxy_ip: str | None = None

    def __post_init__(self) -> None:
        if self.environment not in {"development", "test"}:
            raise ValueError("Only development and test modes are supported by this scaffold")
        if self.trusted_proxy_ip is not None:
            address = ip_address(self.trusted_proxy_ip)
            networks = ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')
            if address.version != 4 or not any(address in ip_network(net) for net in networks):
                raise ValueError('The local proxy must be one explicit private IPv4 address')
            if str(address) != self.trusted_proxy_ip:
                raise ValueError('The local proxy address must be canonical')

    @classmethod
    def from_environment(cls) -> "ApplicationSettings":
        value = os.environ.get('BAUFORTSCHRITT_LOCAL_CONFIG')
        return cls(environment=os.environ.get("BAUFORTSCHRITT_ENV", "development"),
                   local_config=Path(value) if value else None,
                   trusted_proxy_ip=os.environ.get('BAUFORTSCHRITT_TRUSTED_PROXY_IP') or None)


@dataclass(frozen=True)
class ArchiveBinding:
    archive_id: str
    source_id: str
    project_id: str
    camera_id: str
    timezone: str
    root: Path


@dataclass(frozen=True)
class OperatorConfig:
    results_root: Path
    archives: tuple[ArchiveBinding, ...]
    synthetic: bool


def load_operator_config(path: Path) -> OperatorConfig:
    """Explicit local operator authorization, never supplied through an API path."""
    try:
        with path.open('rb') as handle:
            raw = handle.read(65537)
        if len(raw) > 65536:
            raise ValueError()
        value = tomllib.loads(raw.decode())
        if set(value) != {'schema_version', 'acknowledge_local_private_data', 'synthetic', 'results_root', 'archives'} or value['schema_version'] != 1 or value['acknowledge_local_private_data'] is not True or type(value['synthetic']) is not bool:
            raise ValueError()
        if not 1 <= len(value['archives']) <= 100:
            raise ValueError()
        parent = path.resolve().parent
        bindings = []
        seen = set()
        zones = {}
        for item in value['archives']:
            if set(item) != {'archive_id', 'source_id', 'project_id', 'camera_id', 'timezone', 'root'}:
                raise ValueError()
            for key in ('archive_id', 'source_id', 'project_id', 'camera_id'):
                validate_identifier(item[key])
            _validate_timezone(item['timezone'])
            camera_zone(item['timezone'])
            key = (item['project_id'], item['camera_id'], item['archive_id'], item['source_id'])
            scope = key[:2]
            if key in seen or scope in zones and zones[scope] != item['timezone']:
                raise ValueError()
            seen.add(key); zones[scope] = item['timezone']
            bindings.append(ArchiveBinding(**dict(item, root=(parent/Path(item['root'])).resolve())))
        return OperatorConfig((parent/Path(value['results_root'])).resolve(), tuple(bindings), value['synthetic'])
    except (ValueError, KeyError, TypeError, OSError):
        raise EventError('invalid_local_operator_configuration') from None
