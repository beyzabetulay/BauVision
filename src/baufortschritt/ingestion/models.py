"""Source identity and metadata values; no web/ORM/native tool dependencies."""

from dataclasses import asdict, dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re

from baufortschritt.core.config import CameraProfile
from baufortschritt.core.identifiers import CameraId, ProjectId, SourceId


def _integer(value: object, minimum: int = 0) -> None:
    if type(value) is not int or value < minimum:
        raise ValueError("Invalid integer metadata")


def _digest(value: object) -> None:
    if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{64}", value) is None:
        raise ValueError("Invalid SHA-256 digest")


class SourceType(StrEnum):
    VIDEO = "video"
    IMAGE_ARCHIVE = "image_archive"


class RegistrationStatus(StrEnum):
    REGISTERED = "registered"
    REUSED = "reused"
    DUPLICATE_CONTENT = "duplicate_content"


@dataclass(frozen=True)
class AuthorizedLocalSource:
    """Caller-granted root/path reference. Keep this out of public serialization."""

    root: Path = field(repr=False)
    path: Path = field(repr=False)

    def __post_init__(self) -> None:
        if not isinstance(self.root, Path) or not isinstance(self.path, Path):
            raise ValueError("Explicit pathlib references required")
        if "\0" in str(self.root) or "\0" in str(self.path):
            raise ValueError("Invalid local reference")


@dataclass(frozen=True)
class ContentFingerprint:
    sha256: str
    size_bytes: int

    def __post_init__(self) -> None:
        _digest(self.sha256)
        _integer(self.size_bytes)


@dataclass(frozen=True)
class FileIdentity:
    """Observed filesystem identity, excluding access time modified by reads."""

    device: int
    inode: int
    size_bytes: int
    modified_ns: int
    changed_ns: int

    def __post_init__(self) -> None:
        for value in (self.device, self.inode, self.size_bytes):
            _integer(value)
        if type(self.modified_ns) is not int or type(self.changed_ns) is not int:
            raise ValueError("Invalid file observation")


@dataclass(frozen=True)
class FingerprintedFile:
    content: ContentFingerprint
    identity: FileIdentity

    def __post_init__(self) -> None:
        if not isinstance(self.content, ContentFingerprint) or not isinstance(self.identity, FileIdentity) or self.content.size_bytes != self.identity.size_bytes:
            raise ValueError("Inconsistent fingerprint identity")


@dataclass(frozen=True)
class CameraProfileReference:
    project_id: ProjectId
    camera_id: CameraId
    schema_version: int
    sha256: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "project_id", ProjectId(self.project_id))
        object.__setattr__(self, "camera_id", CameraId(self.camera_id))
        _integer(self.schema_version, 1)
        _digest(self.sha256)

    @classmethod
    def from_profile(cls, profile: CameraProfile) -> "CameraProfileReference":
        if not isinstance(profile, CameraProfile):
            raise ValueError("Validated camera profile required")
        values = asdict(profile)
        if profile.schema_version == 1:
            values.pop("recognition")
            values.pop("weekday_region")
        encoded = json.dumps(values, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        return cls(ProjectId(profile.project_id), CameraId(profile.camera_id), profile.schema_version, hashlib.sha256(encoded).hexdigest())


@dataclass(frozen=True)
class VideoMetadata:
    stream_index: int
    container_format: str | None = None
    codec: str | None = None
    width: int | None = None
    height: int | None = None
    nominal_frame_rate: Fraction | None = None
    average_frame_rate: Fraction | None = None
    stream_duration_seconds: Decimal | None = None
    container_duration_seconds: Decimal | None = None
    file_size_bytes: int | None = None
    declared_frame_count: int | None = None
    inspector_version: str | None = None

    def __post_init__(self) -> None:
        _integer(self.stream_index)
        for value in (self.width, self.height):
            if value is not None:
                _integer(value, 1)
        for value in (self.file_size_bytes, self.declared_frame_count):
            if value is not None:
                _integer(value)
        for value in (self.nominal_frame_rate, self.average_frame_rate):
            if value is not None and (not isinstance(value, Fraction) or value <= 0):
                raise ValueError("Invalid rational frame rate")
        for value in (self.stream_duration_seconds, self.container_duration_seconds):
            if value is not None and (not isinstance(value, Decimal) or not value.is_finite() or value < 0):
                raise ValueError("Invalid duration")
        for value in (self.container_format, self.codec, self.inspector_version):
            if value is not None and (not isinstance(value, str) or re.fullmatch(r"[A-Za-z0-9_,.+~:-]{1,128}", value) is None):
                raise ValueError("Invalid metadata label")
        if self.declared_frame_count == 0 and self.stream_duration_seconds is not None and self.stream_duration_seconds > 0:
            raise ValueError("Contradictory video frame count")

    @property
    def duration_seconds(self) -> Decimal | None:
        return self.stream_duration_seconds if self.stream_duration_seconds is not None else self.container_duration_seconds


@dataclass(frozen=True)
class SourceProvenance:
    registered_at_utc: datetime
    engine_version: str

    def __post_init__(self) -> None:
        if not isinstance(self.registered_at_utc, datetime) or self.registered_at_utc.utcoffset() is None or self.registered_at_utc.utcoffset().total_seconds() != 0:
            raise ValueError("UTC audit time required")
        if not isinstance(self.engine_version, str) or not self.engine_version:
            raise ValueError("Engine version required")


@dataclass(frozen=True)
class SourceRegistration:
    """Path/filename-free record; no capture timestamps or implicit image coverage."""

    source_id: SourceId
    project_id: ProjectId
    camera_id: CameraId
    source_type: SourceType
    file: FingerprintedFile
    profile: CameraProfileReference
    provenance: SourceProvenance
    metadata: VideoMetadata | None

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_id", SourceId(self.source_id))
        object.__setattr__(self, "project_id", ProjectId(self.project_id))
        object.__setattr__(self, "camera_id", CameraId(self.camera_id))
        if not isinstance(self.source_type, SourceType) or not isinstance(self.file, FingerprintedFile) or not isinstance(self.profile, CameraProfileReference) or not isinstance(self.provenance, SourceProvenance):
            raise ValueError("Invalid registration values")
        if (self.project_id, self.camera_id) != (self.profile.project_id, self.profile.camera_id):
            raise ValueError("Profile association mismatch")
        if self.source_type == SourceType.VIDEO and not isinstance(self.metadata, VideoMetadata):
            raise ValueError("Video metadata required")
        if self.source_type == SourceType.IMAGE_ARCHIVE and self.metadata is not None:
            raise ValueError("Archive metadata is not inspected")
        if self.metadata is not None and self.metadata.file_size_bytes is not None and self.metadata.file_size_bytes != self.file.content.size_bytes:
            raise ValueError("Inconsistent reported file size")


@dataclass(frozen=True)
class RegistrationResult:
    registration: SourceRegistration
    status: RegistrationStatus
    duplicate_source_ids: tuple[SourceId, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.registration, SourceRegistration) or not isinstance(self.status, RegistrationStatus) or not isinstance(self.duplicate_source_ids, tuple):
            raise ValueError("Invalid registration result")
        if any(not isinstance(value, SourceId) for value in self.duplicate_source_ids):
            raise ValueError("Invalid duplicate reference")
        if len(set(self.duplicate_source_ids)) != len(self.duplicate_source_ids) or self.registration.source_id in self.duplicate_source_ids:
            raise ValueError("Invalid duplicate identity")
        if bool(self.duplicate_source_ids) != (self.status == RegistrationStatus.DUPLICATE_CONTENT):
            raise ValueError("Inconsistent registration status")
