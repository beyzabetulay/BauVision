"""Reusable local source inventory, independent of application and OCR layers."""

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.ffprobe import FfprobeConfig, FfprobeInspector, parse_video_metadata
from baufortschritt.ingestion.fingerprint import fingerprint_file
from baufortschritt.ingestion.inventory import SourceInventory, VideoInspector
from baufortschritt.ingestion.models import (
    AuthorizedLocalSource, CameraProfileReference, ContentFingerprint,
    RegistrationResult, RegistrationStatus, SourceRegistration, SourceType, VideoMetadata,
)
from baufortschritt.ingestion.decoder import DecodeLimits, PyAvDecoder, SequentialDecoder
from baufortschritt.ingestion.diagnostic import DiagnosticFrameExporter
from baufortschritt.ingestion.frames import DecodedFrame, FrameData, FrameProvenance
from baufortschritt.ingestion.progress import (
    CancellationToken, DecoderInfo, IngestionProgress, IngestionResult, ProcessingState, VideoWarning,
)
from baufortschritt.ingestion.video import VideoIngestor

__all__ = [
    "AuthorizedLocalSource", "CameraProfileReference", "ContentFingerprint", "ErrorCode",
    "FfprobeConfig", "FfprobeInspector", "InventoryError", "RegistrationResult",
    "RegistrationStatus", "SourceInventory", "SourceRegistration", "SourceType",
    "VideoInspector", "VideoMetadata", "fingerprint_file", "parse_video_metadata",
    "CancellationToken", "DecodeLimits", "DecodedFrame", "DecoderInfo", "DiagnosticFrameExporter",
    "FrameData", "FrameProvenance", "IngestionProgress", "IngestionResult", "ProcessingState",
    "PyAvDecoder", "SequentialDecoder", "VideoIngestor", "VideoWarning",
]
