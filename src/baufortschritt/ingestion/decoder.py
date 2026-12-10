"""FR-VID-001/002: PyAV adapter, paired pixels/PTS from the same AVFrame."""

from collections.abc import Generator, Iterator
from contextlib import contextmanager, AbstractContextManager
from dataclasses import dataclass
from fractions import Fraction
import math
import struct
from typing import BinaryIO, Protocol

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.frames import FrameData
from baufortschritt.ingestion.progress import DecoderInfo
from baufortschritt.ingestion.streams import select_video_stream_index


@dataclass(frozen=True)
class DecodeLimits:
    max_frame_bytes: int = 96 * 1024 * 1024
    max_packet_bytes: int = 64 * 1024 * 1024
    max_elapsed_seconds: float | None = None
    max_decode_seconds: float = 300.0

    def __post_init__(self) -> None:
        for value in (self.max_frame_bytes, self.max_packet_bytes):
            if type(value) is not int or value < 1:
                raise ValueError("Invalid decoding byte limit")
        for value in (self.max_elapsed_seconds, self.max_decode_seconds):
            if value is not None and (isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0):
                raise ValueError("Invalid processing time limit")
        if self.max_decode_seconds is None:
            raise ValueError("A decoding time budget is required")


class VideoSession(Protocol):
    stream_index: int
    declared_frame_count: int | None
    info: DecoderInfo

    def frames(self) -> Generator[FrameData, None, None]: ...


class SequentialDecoder(Protocol):
    def open(self, file: BinaryIO, stream_index: int, limits: DecodeLimits) -> AbstractContextManager[VideoSession]: ...


class _OpaqueInput:
    """Never pass the private filename to libavformat or native diagnostics."""

    name = "authorized-local-source"

    def __init__(self, file: BinaryIO, max_read_bytes: int):
        self._file = file
        self._max_read_bytes = max_read_bytes

    def read(self, size: int) -> bytes:
        if type(size) is not int or size < 0 or size > self._max_read_bytes:
            raise InventoryError(ErrorCode.RESOURCE_LIMIT)
        return self._file.read(size)

    def seek(self, offset: int, whence: int = 0) -> int:
        return self._file.seek(offset, whence)

    def tell(self) -> int:
        return self._file.tell()

    def readable(self) -> bool:
        return True

    def seekable(self) -> bool:
        return True


def _deny_external_io(*_args):
    raise InventoryError(ErrorCode.INVALID_SOURCE)


class _PyAvSession:
    def __init__(self, container, stream, limits: DecodeLimits, info: DecoderInfo):
        self._container = container
        self._stream = stream
        self._limits = limits
        self.stream_index = stream.index
        self.declared_frame_count = stream.frames if stream.frames > 0 else None
        self.info = info

    def _check_geometry(self, width: int, height: int) -> None:
        if width * height * 3 > self._limits.max_frame_bytes:
            raise InventoryError(ErrorCode.RESOURCE_LIMIT)

    def frames(self) -> Generator[FrameData, None, None]:
        self._check_geometry(self._stream.codec_context.width, self._stream.codec_context.height)
        for packet in self._container.demux(self._stream):
            if packet.stream.index != self.stream_index:
                raise InventoryError(ErrorCode.STREAM_MISMATCH)
            if packet.is_corrupt:
                raise InventoryError(ErrorCode.CORRUPT_MEDIA)
            if packet.size > self._limits.max_packet_bytes:
                raise InventoryError(ErrorCode.RESOURCE_LIMIT)
            # demux's final flush packet is decoded as well: delayed B frames matter.
            for native in packet.decode():
                if native.is_corrupt:
                    raise InventoryError(ErrorCode.CORRUPT_MEDIA)
                self._check_geometry(native.width, native.height)
                rgb = native.reformat(format="rgb24")
                plane = rgb.planes[0]
                row_bytes = native.width * 3
                view = memoryview(plane)
                # Remove native row alignment; never expose reused native buffers.
                pixels = b"".join(view[row * plane.line_size:row * plane.line_size + row_bytes]
                                  for row in range(native.height))
                matrix = next((struct.unpack("=9i", bytes(data)) for data in native.side_data
                               if data.type.name == "DISPLAYMATRIX"), None)
                yield FrameData(
                    native.width, native.height, pixels, native.pts,
                    None if native.time_base is None else Fraction(native.time_base),
                    native.rotation,
                    display_matrix=matrix,
                )


class PyAvDecoder:
    """Optional dependency, loaded only when decoding is actually requested."""

    @contextmanager
    def open(self, file: BinaryIO, stream_index: int, limits: DecodeLimits) -> Iterator[VideoSession]:
        try:
            import av
        except ImportError:
            raise InventoryError(ErrorCode.DECODER_MISSING) from None
        try:
            with av.open(
                _OpaqueInput(file, max(32768, limits.max_packet_bytes)), mode="r", io_open=_deny_external_io,
                buffer_size=32768,
                options={
                    "protocol_whitelist": "file",
                    "format_whitelist": "mov,matroska,webm,avi,mpeg,mpegts,ogg,flv",
                    "err_detect": "explode",
                    "threads": "1",
                },
            ) as container:
                selected = select_video_stream_index(
                    (stream.index, bool(stream.disposition & type(stream.disposition).default),
                     bool(stream.disposition & type(stream.disposition).attached_pic))
                    for stream in container.streams.video
                )
                if selected != stream_index:
                    raise InventoryError(ErrorCode.STREAM_MISMATCH)
                stream = next(value for value in container.streams.video if value.index == selected)
                stream.codec_context.thread_count = 1
                stream.codec_context.options = {"err_detect": "explode"}
                info = DecoderInfo("pyav", av.__version__, tuple(sorted(av.library_versions.items())))
                yield _PyAvSession(container, stream, limits, info)
        except InventoryError:
            raise
        except av.error.FFmpegError:
            raise InventoryError(ErrorCode.CORRUPT_MEDIA) from None
        except (OSError, ValueError, OverflowError):
            raise InventoryError(ErrorCode.DECODE_FAILED) from None
