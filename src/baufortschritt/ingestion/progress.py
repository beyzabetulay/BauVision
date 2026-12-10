"""FR-VID-003: cooperative cancellation, measured counters and explicit outcomes."""

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
import math
from threading import Event

from baufortschritt.ingestion.errors import ErrorCode


class ProcessingState(StrEnum):
    RUNNING = "running"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    FAILED = "failed"


class VideoWarning(StrEnum):
    MISSING_TIMING = "missing_frame_timing"
    NONMONOTONIC_PTS = "nonmonotonic_presentation_time"
    UNVERIFIED_COVERAGE = "unverified_decode_coverage"


class CancellationToken:
    def __init__(self) -> None:
        self._event = Event()

    def cancel(self) -> None:
        self._event.set()

    def is_cancelled(self) -> bool:
        return self._event.is_set()


@dataclass(frozen=True)
class IngestionProgress:
    state: ProcessingState
    decoded_frames: int
    delivered_frames: int
    video_relative_seconds: Fraction | None
    declared_total_frames: int | None
    elapsed_seconds: float
    warning_count: int
    error_count: int
    decoding_seconds: float = 0.0
    consumer_seconds: float = 0.0

    def __post_init__(self) -> None:
        if not isinstance(self.state, ProcessingState):
            raise ValueError("Invalid processing state")
        for value in (self.decoded_frames, self.delivered_frames, self.warning_count, self.error_count):
            if type(value) is not int or value < 0:
                raise ValueError("Invalid processing counter")
        if self.delivered_frames > self.decoded_frames:
            raise ValueError("Inconsistent delivery counter")
        if self.declared_total_frames is not None and (type(self.declared_total_frames) is not int or self.declared_total_frames < 0):
            raise ValueError("Invalid declared total")
        if isinstance(self.elapsed_seconds, bool) or not isinstance(self.elapsed_seconds, (int, float)) or not math.isfinite(self.elapsed_seconds) or self.elapsed_seconds < 0:
            raise ValueError("Invalid elapsed time")
        if self.video_relative_seconds is not None and not isinstance(self.video_relative_seconds, Fraction):
            raise ValueError("Invalid video position")
        for value in (self.decoding_seconds, self.consumer_seconds):
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
                raise ValueError("Invalid phase duration")


@dataclass(frozen=True)
class DecoderInfo:
    name: str
    version: str
    libraries: tuple[tuple[str, tuple[int, ...]], ...] = ()


@dataclass(frozen=True)
class IngestionResult:
    progress: IngestionProgress
    warnings: tuple[VideoWarning, ...]
    error_code: ErrorCode | None = None
    decoder: DecoderInfo | None = None
    declared_count_matched: bool = False

    def __post_init__(self) -> None:
        if self.progress.state == ProcessingState.RUNNING:
            raise ValueError("A result must be terminal")
        if (self.error_code is not None) != (self.progress.state == ProcessingState.FAILED):
            raise ValueError("Inconsistent failure result")
        if self.progress.error_count != int(self.error_code is not None):
            raise ValueError("Inconsistent error accounting")
        if len(set(self.warnings)) != len(self.warnings) or any(not isinstance(value, VideoWarning) for value in self.warnings):
            raise ValueError("Invalid warnings")
        if self.declared_count_matched and (self.progress.state != ProcessingState.COMPLETED or self.progress.declared_total_frames != self.progress.decoded_frames):
            raise ValueError("Invalid count verification")
