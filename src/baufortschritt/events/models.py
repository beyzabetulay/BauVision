"""FR-EVT-001/002/004: image evidence, civil precision and event provenance."""

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, datetime, timezone
from enum import StrEnum
import hashlib
import json

from baufortschritt.timestamps.validation.slots import camera_zone
from baufortschritt.core.config import _validate_timezone
from baufortschritt.core.identifiers import validate_identifier


class EventError(ValueError):
    """Sanitized codes only; never propagate source paths or decoder messages."""
    def __init__(self, code: str):
        self.code = code
        super().__init__(code)


class ObservationState(StrEnum):
    PRESENT = 'PRESENT'
    ABSENT = 'ABSENT'
    UNKNOWN = 'UNKNOWN'


EVENT_TYPES = frozenset({
    'CRANE_MAST_FIRST_VISIBLE', 'CRANE_PARTS_VISIBLE', 'EARTHWORK_OBSERVED',
    'EXCAVATION_VISIBLE', 'FOUNDATION_SLAB_VISIBLE', 'WALLS_VISIBLE',
    'COLUMNS_VISIBLE', 'FLOOR_SLAB_VISIBLE', 'MATERIAL_STOCK_CHANGED',
    'MANUAL_OBSERVATION',
})


def canonical(value) -> str:
    if is_dataclass(value):
        value = asdict(value)
    return json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False, allow_nan=False)


def digest(value) -> str:
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def calendar_day(value: str | None) -> str | None:
    if value is None or value == '':
        return None
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError()
    except (ValueError, TypeError):
        raise EventError('invalid_observation_date') from None
    return value


@dataclass(frozen=True)
class ObservationTime:
    timezone: str
    day: str | None = None
    hour: int | None = None
    exact_timestamp: str | None = None
    origin: str = 'unknown'
    review_reference: str | None = None
    unresolved_candidate: str | None = None
    hour_resolution: str = field(init=False, default='unavailable')

    def __post_init__(self):
        try:
            _validate_timezone(self.timezone)
            zone = camera_zone(self.timezone)
        except (OSError, ValueError, TypeError):
            raise EventError('invalid_timezone') from None
        object.__setattr__(self, 'day', calendar_day(self.day))
        if self.review_reference is not None:
            validate_identifier(self.review_reference)
        if self.hour is not None and (type(self.hour) is not int or not 0 <= self.hour <= 23 or self.day is None):
            raise EventError('invalid_observation_hour')
        if self.day is not None and (self.origin not in {'reviewed_mapping', 'reviewed_exact'} or not self.review_reference):
            raise EventError('reviewed_date_reference_required')
        if self.day is None and (self.origin != 'unknown' or self.exact_timestamp is not None):
            raise EventError('unresolved_observation_time')
        if self.unresolved_candidate is not None and len(self.unresolved_candidate) > 256:
            raise EventError('candidate_too_long')
        if self.exact_timestamp is not None:
            try:
                instant = datetime.fromisoformat(self.exact_timestamp)
                if instant.utcoffset() is None:
                    raise ValueError()
                local = instant.astimezone(zone)
                # The supplied civil time/offset must really exist in this camera zone.
                if (instant.replace(tzinfo=None) != local.replace(tzinfo=None)
                        or instant.utcoffset() != local.utcoffset()
                        or local.date().isoformat() != self.day
                        or (self.hour is not None and self.hour != local.hour)):
                    raise ValueError()
                object.__setattr__(self, 'hour', local.hour)
                object.__setattr__(self, 'hour_resolution', 'exact_offset_supplied')
            except (ValueError, TypeError, OverflowError):
                raise EventError('invalid_exact_timestamp') from None
        elif self.hour is not None:
            local = datetime.fromisoformat(self.day).replace(hour=self.hour)
            occurrences = set()
            for fold in (0, 1):
                aware = local.replace(tzinfo=zone, fold=fold)
                try:
                    utc = aware.astimezone(timezone.utc)
                    if utc.astimezone(zone).replace(tzinfo=None) == local:
                        occurrences.add(utc)
                except (ValueError, OverflowError):
                    pass
            object.__setattr__(self, 'hour_resolution', {0: 'nonexistent', 1: 'unique', 2: 'ambiguous'}[len(occurrences)])

    @property
    def precision(self):
        return 'exact' if self.exact_timestamp is not None else 'hour' if self.hour is not None else 'day' if self.day else 'unknown'

    def record(self):
        return dict(asdict(self), precision=self.precision)


@dataclass(frozen=True)
class ImageReference:
    image_id: str
    frame_id: str
    source_id: str
    project_id: str
    camera_id: str
    archive_index_sha256: str
    image_sha256: str | None
    width: int | None
    height: int | None
    pts: int | None = None
    time_base_num: int | None = None
    time_base_den: int | None = None
    pts_seconds: str | None = None
    source_fingerprint: str | None = None


@dataclass(frozen=True)
class Analysis:
    state: ObservationState
    features: dict
    reasons: tuple[str, ...]
    duration_seconds: float


@dataclass(frozen=True)
class Observation:
    observation_id: str
    image: ImageReference
    time: ObservationTime
    state: ObservationState
    processed: bool
    detector_id: str
    detector_version: str
    configuration_sha256: str
    features: dict
    reasons: tuple[str, ...]
    duration_seconds: float
    capture_group: str | None = None
    source_order: int | None = None
    cache_hit: bool = False
    origin: str = 'detector'

    def record(self):
        return dict(asdict(self), time=self.time.record())


@dataclass(frozen=True)
class ConstructionEvent:
    event_id: str
    project_id: str
    camera_id: str
    event_type: str
    origin: str
    detector_id: str | None
    detector_version: str | None
    configuration_sha256: str | None
    interval_start: str | None
    interval_end: str | None
    first_observed: dict | None
    last_known_absent: dict | None
    supporting_observations: tuple[str, ...]
    evidence_images: tuple[str, ...]
    unknown_observations: tuple[str, ...]
    independent_support: int
    verification_status: str
    reasons: tuple[str, ...]
    limitations: tuple[str, ...]
    history: tuple[dict, ...]
    description: str | None = None
    confirmed_day: str | None = None
    schedule_activity_ref: str | None = None
    # Manual activity spans require explicit supplied bounds; appearance intervals
    # are never continuous work durations. Soll information remains unavailable.
    activity_start: str | None = None
    activity_end: str | None = None
    timeline_role: str = 'observed'
