"""Atomic in-memory registration; byte identity never replaces project association."""

from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from typing import Protocol
from uuid import uuid4

from baufortschritt import __version__
from baufortschritt.core.config import CameraProfile
from baufortschritt.core.identifiers import CameraId, ProjectId, SourceId
from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.ffprobe import FfprobeInspector
from baufortschritt.ingestion.fingerprint import fingerprint_file, resolve_source
from baufortschritt.ingestion.models import (
    AuthorizedLocalSource, CameraProfileReference, FingerprintedFile, RegistrationResult,
    RegistrationStatus, SourceProvenance, SourceRegistration, SourceType, VideoMetadata,
)


class VideoInspector(Protocol):
    def inspect(self, source: AuthorizedLocalSource) -> VideoMetadata: ...


def determine_source_type(path: Path) -> SourceType:
    name = path.name.lower()
    if name.endswith((".mp4", ".webm", ".mkv", ".mov", ".avi", ".m4v", ".mpeg", ".mpg", ".ts", ".ogg", ".ogv", ".flv")):
        return SourceType.VIDEO
    if name.endswith((".zip", ".tar", ".tar.gz", ".tgz", ".7z")):
        return SourceType.IMAGE_ARCHIVE
    raise InventoryError(ErrorCode.UNSUPPORTED_TYPE)


class SourceInventory:
    """No database, copies or uploads. Caller authorization precedes this boundary.

    Each instance is a process-local inventory; callers own its lifecycle. Only
    the final dictionary transaction is locked. Hashing/probing can run concurrently.
    """

    def __init__(self, inspector: VideoInspector | None = None):
        self._inspector = inspector if inspector is not None else FfprobeInspector()
        self._registrations: dict[SourceId, SourceRegistration] = {}
        self._locations: dict[SourceId, Path] = {}
        self._lock = RLock()

    @property
    def registrations(self) -> tuple[SourceRegistration, ...]:
        """Internal engine records, not an authorized multi-project API listing."""
        with self._lock:
            return tuple(self._registrations.values())

    def register(
        self, source: AuthorizedLocalSource, *, project_id: str, camera_id: str,
        profile: CameraProfile, source_type: SourceType | None = None, source_id: str | None = None,
    ) -> RegistrationResult:
        try:
            project = ProjectId(project_id)
            camera = CameraId(camera_id)
            requested_id = SourceId(source_id) if source_id is not None else None
            profile_ref = CameraProfileReference.from_profile(profile)
        except ValueError:
            raise InventoryError(ErrorCode.INVALID_ASSOCIATION) from None
        if (project, camera) != (profile_ref.project_id, profile_ref.camera_id):
            raise InventoryError(ErrorCode.INVALID_ASSOCIATION)
        path = resolve_source(source)
        kind = determine_source_type(path) if source_type is None else source_type
        if not isinstance(kind, SourceType):
            raise InventoryError(ErrorCode.UNSUPPORTED_TYPE)

        before = fingerprint_file(source)
        metadata = self._inspector.inspect(source) if kind == SourceType.VIDEO else None
        # A second bounded pass also detects persistent same-size edits even when
        # coarse/Windows timestamps cannot distinguish them. No record on failure.
        after = fingerprint_file(source)
        if before != after or resolve_source(source) != path:
            raise InventoryError(ErrorCode.SOURCE_CHANGED)
        if kind == SourceType.VIDEO and not isinstance(metadata, VideoMetadata):
            raise InventoryError(ErrorCode.INVALID_METADATA)
        if metadata is not None and metadata.file_size_bytes is not None and metadata.file_size_bytes != before.content.size_bytes:
            raise InventoryError(ErrorCode.INVALID_METADATA)

        with self._lock:
            if requested_id in self._registrations:
                existing = self._registrations[requested_id]
                if self._same_registration(existing, path, project, camera, kind, before, profile_ref, metadata):
                    return RegistrationResult(existing, RegistrationStatus.REUSED)
                raise InventoryError(ErrorCode.REGISTRATION_CONFLICT)
            if requested_id is None:
                for existing in self._registrations.values():
                    if self._same_registration(existing, path, project, camera, kind, before, profile_ref, metadata):
                        return RegistrationResult(existing, RegistrationStatus.REUSED)
            # Duplicate references never reveal registration IDs from another project.
            duplicates = tuple(sorted(
                entry.source_id for entry in self._registrations.values()
                if entry.project_id == project and entry.file.content == before.content
            ))
            identifier = requested_id or SourceId("src_" + uuid4().hex)
            while identifier in self._registrations:
                identifier = SourceId("src_" + uuid4().hex)
            registration = SourceRegistration(
                source_id=identifier, project_id=project, camera_id=camera, source_type=kind,
                file=before, profile=profile_ref,
                provenance=SourceProvenance(datetime.now(timezone.utc), __version__), metadata=metadata,
            )
            self._registrations[identifier] = registration
            self._locations[identifier] = path
            status = RegistrationStatus.DUPLICATE_CONTENT if duplicates else RegistrationStatus.REGISTERED
            return RegistrationResult(registration, status, duplicates)

    def _same_registration(
        self, existing: SourceRegistration, path: Path, project: ProjectId, camera: CameraId,
        kind: SourceType, file: FingerprintedFile, profile: CameraProfileReference, metadata: VideoMetadata | None,
    ) -> bool:
        return (
            self._locations[existing.source_id] == path and existing.project_id == project
            and existing.camera_id == camera and existing.source_type == kind
            and existing.file == file and existing.profile == profile and existing.metadata == metadata
        )
