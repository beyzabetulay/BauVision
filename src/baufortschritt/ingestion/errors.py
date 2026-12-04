"""Classified errors that never include source paths, filenames or native stderr."""

from enum import StrEnum


class ErrorCode(StrEnum):
    INVALID_ASSOCIATION = "invalid_association"
    INVALID_SOURCE = "invalid_source"
    OUTSIDE_ROOT = "outside_authorized_root"
    UNREADABLE = "source_unreadable"
    SOURCE_CHANGED = "source_changed"
    UNSUPPORTED_TYPE = "unsupported_source_type"
    PROBE_MISSING = "ffprobe_missing"
    PROBE_FAILED = "ffprobe_failed"
    PROBE_TIMEOUT = "ffprobe_timeout"
    INVALID_METADATA = "invalid_video_metadata"
    NO_VIDEO = "no_video_stream"
    REGISTRATION_CONFLICT = "registration_conflict"
    CANCELLED = "operation_cancelled"
    SOURCE_MISMATCH = "registered_source_mismatch"
    STREAM_MISMATCH = "registered_stream_mismatch"
    DECODER_MISSING = "decoder_dependency_missing"
    DECODE_FAILED = "video_decode_failed"
    CORRUPT_MEDIA = "corrupt_or_incomplete_video"
    RESOURCE_LIMIT = "decoding_resource_limit"
    CONSUMER_FAILED = "frame_consumer_failed"
    PROGRESS_FAILED = "progress_callback_failed"
    EXPORT_FAILED = "diagnostic_export_failed"
    OCR_INPUT = "invalid_ocr_input"
    OCR_DEPENDENCY = "ocr_dependency_missing"
    OCR_MISSING = "tesseract_missing"
    OCR_LANGUAGE = "ocr_language_unavailable"
    OCR_FAILED = "ocr_execution_failed"
    OCR_TIMEOUT = "ocr_timeout"
    OCR_ENCODING = "ocr_encoding_failed"
    OCR_MALFORMED = "malformed_ocr_response"


class InventoryError(Exception):
    def __init__(self, code: ErrorCode):
        self.code = code
        super().__init__(code.value)
