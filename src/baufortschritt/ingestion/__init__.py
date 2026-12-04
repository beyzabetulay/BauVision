"""Reusable local source inventory, independent of application and OCR layers."""

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.ffprobe import FfprobeConfig, FfprobeInspector, parse_video_metadata
from baufortschritt.ingestion.fingerprint import fingerprint_file
from baufortschritt.ingestion.inventory import SourceInventory, VideoInspector
from baufortschritt.ingestion.models import (
    AuthorizedLocalSource, CameraProfileReference, ContentFingerprint,
    RegistrationResult, RegistrationStatus, SourceRegistration, SourceType, VideoMetadata,
)

__all__ = [
    "AuthorizedLocalSource", "CameraProfileReference", "ContentFingerprint", "ErrorCode",
    "FfprobeConfig", "FfprobeInspector", "InventoryError", "RegistrationResult",
    "RegistrationStatus", "SourceInventory", "SourceRegistration", "SourceType",
    "VideoInspector", "VideoMetadata", "fingerprint_file", "parse_video_metadata",
]
