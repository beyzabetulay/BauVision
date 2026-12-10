"""FR-VID-001: decoder-independent immutable RGB frames and exact provenance."""

from dataclasses import dataclass, field
from fractions import Fraction

from baufortschritt.core.identifiers import CameraId, ProjectId, SourceId
from baufortschritt.ingestion.models import ContentFingerprint, SourceRegistration


@dataclass(frozen=True)
class FrameProvenance:
    source_id: SourceId
    content: ContentFingerprint
    project_id: ProjectId
    camera_id: CameraId
    stream_index: int
    ordinal: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "source_id", SourceId(self.source_id))
        object.__setattr__(self, "project_id", ProjectId(self.project_id))
        object.__setattr__(self, "camera_id", CameraId(self.camera_id))
        if not isinstance(self.content, ContentFingerprint):
            raise ValueError("Invalid source fingerprint")
        if type(self.stream_index) is not int or self.stream_index < 0 or type(self.ordinal) is not int or self.ordinal < 1:
            raise ValueError("Invalid frame locator")

    @classmethod
    def from_registration(cls, registration: SourceRegistration, ordinal: int) -> "FrameProvenance":
        if registration.metadata is None:
            raise ValueError("Video registration required")
        return cls(registration.source_id, registration.file.content, registration.project_id,
                   registration.camera_id, registration.metadata.stream_index, ordinal)


@dataclass(frozen=True)
class FrameData:
    """Owned packed RGB24 bytes, top-to-bottom rows, no stride padding or rotation."""

    width: int
    height: int
    pixels: bytes = field(repr=False)
    pts: int | None = None
    time_base: Fraction | None = None
    rotation_ccw_degrees: int = 0
    pixel_format: str = "rgb24"
    channel_order: str = "RGB"
    display_matrix: tuple[int, ...] | None = None

    def __post_init__(self) -> None:
        if type(self.width) is not int or type(self.height) is not int or min(self.width, self.height) < 1:
            raise ValueError("Invalid frame geometry")
        if not isinstance(self.pixels, bytes) or len(self.pixels) != self.width * self.height * 3:
            raise ValueError("Invalid packed RGB payload")
        if self.pixel_format != "rgb24" or self.channel_order != "RGB":
            raise ValueError("Unsupported pixel contract")
        if self.pts is not None and type(self.pts) is not int:
            raise ValueError("Invalid presentation timestamp")
        if self.time_base is not None and (not isinstance(self.time_base, Fraction) or self.time_base <= 0):
            raise ValueError("Invalid time base")
        if type(self.rotation_ccw_degrees) is not int or not -180 <= self.rotation_ccw_degrees <= 180:
            raise ValueError("Invalid display rotation")
        if self.display_matrix is not None and (not isinstance(self.display_matrix, tuple) or len(self.display_matrix) != 9 or any(type(value) is not int or not -(2**31) <= value < 2**31 for value in self.display_matrix)):
            raise ValueError("Invalid display matrix")

    @property
    def presentation_seconds(self) -> Fraction | None:
        return None if self.pts is None or self.time_base is None else self.pts * self.time_base


@dataclass(frozen=True)
class DecodedFrame:
    provenance: FrameProvenance
    image: FrameData
    video_relative_seconds: Fraction | None

    def __post_init__(self) -> None:
        if not isinstance(self.provenance, FrameProvenance) or not isinstance(self.image, FrameData):
            raise ValueError("Invalid decoded frame")
        if self.video_relative_seconds is not None and (not isinstance(self.video_relative_seconds, Fraction) or self.image.presentation_seconds is None):
            raise ValueError("Invalid relative presentation time")
