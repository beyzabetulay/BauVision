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


class InventoryError(Exception):
    def __init__(self, code: ErrorCode):
        self.code = code
        super().__init__(code.value)
