"""Header-only local ffprobe inspection; no frame counting/decoding requests."""

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import json
import math
import os
from pathlib import Path
import re
import subprocess
from typing import Callable

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.fingerprint import observe_identity, resolve_source
from baufortschritt.ingestion.models import AuthorizedLocalSource, VideoMetadata
from baufortschritt.ingestion.streams import select_video_stream_index


def _unknown(value: object) -> bool:
    return value is None or value == "" or value == "N/A"


def _int(value: object) -> int | None:
    if _unknown(value):
        return None
    if type(value) is int and value >= 0:
        return value
    if isinstance(value, str) and len(value) <= 128 and re.fullmatch(r"[0-9]+", value):
        return int(value)
    raise ValueError("Invalid integer metadata")


def _duration(value: object) -> Decimal | None:
    if _unknown(value):
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)) or len(str(value)) > 128:
        raise ValueError("Invalid duration")
    result = Decimal(value)
    if not result.is_finite() or result < 0:
        raise ValueError("Invalid duration")
    return result


def _rate(value: object) -> Fraction | None:
    if _unknown(value) or value == "0/0":
        return None
    if isinstance(value, bool) or not isinstance(value, (str, int, Decimal)) or len(str(value)) > 128:
        raise ValueError("Invalid frame rate")
    # A short JSON exponent must not expand into an enormous Fraction integer.
    if isinstance(value, Decimal) and (not value.is_finite() or abs(value.as_tuple().exponent) > 128):
        raise ValueError("Invalid frame rate")
    if isinstance(value, str) and re.fullmatch(r"[0-9]+(?:/[0-9]+|\.[0-9]+)?", value) is None:
        raise ValueError("Invalid frame rate")
    result = Fraction(value)
    if result <= 0:
        raise ValueError("Invalid frame rate")
    return result


def _dimension(value: object) -> int | None:
    # ffprobe can emit zero when header-only inspection cannot resolve geometry.
    result = _int(value)
    return None if result == 0 else result


def _reject_constant(_value: str):
    raise ValueError("Non-finite JSON value")


def _unique_object(pairs: list[tuple[str, object]]) -> dict:
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse_video_metadata(payload: str) -> VideoMetadata:
    """Default non-cover video stream first, then lowest numeric stream index."""
    try:
        root = json.loads(payload, parse_float=Decimal, parse_constant=_reject_constant, object_pairs_hook=_unique_object)
        if not isinstance(root, dict) or not isinstance(root.get("streams"), list):
            raise ValueError("Missing stream structure")
        candidates = []
        videos = {}
        indices = set()
        for stream in root["streams"]:
            if not isinstance(stream, dict):
                raise ValueError("Invalid stream structure")
            index = _int(stream.get("index"))
            if index is None or index in indices:
                raise ValueError("Invalid stream identity")
            indices.add(index)
            if stream.get("codec_type") != "video":
                continue
            disposition = stream.get("disposition", {})
            if not isinstance(disposition, dict):
                raise ValueError("Invalid stream disposition")
            attached = _int(disposition.get("attached_pic", 0))
            default = _int(disposition.get("default", 0))
            if attached not in (0, 1) or default not in (0, 1):
                raise ValueError("Invalid stream disposition")
            candidates.append((index, bool(default), bool(attached)))
            videos[index] = stream
        index = select_video_stream_index(candidates)
        video = videos[index]
        container = root.get("format", {})
        program = root.get("program_version", {})
        if not isinstance(container, dict) or not isinstance(program, dict):
            raise ValueError("Invalid metadata structure")
        return VideoMetadata(
            stream_index=index, container_format=None if _unknown(container.get("format_name")) else container.get("format_name"), codec=None if _unknown(video.get("codec_name")) else video.get("codec_name"),
            width=_dimension(video.get("width")), height=_dimension(video.get("height")),
            nominal_frame_rate=_rate(video.get("r_frame_rate")), average_frame_rate=_rate(video.get("avg_frame_rate")),
            stream_duration_seconds=_duration(video.get("duration")), container_duration_seconds=_duration(container.get("duration")),
            file_size_bytes=_int(container.get("size")), declared_frame_count=_int(video.get("nb_frames")),
            inspector_version=None if _unknown(program.get("version")) else program.get("version"),
        )
    except (ValueError, TypeError, InvalidOperation, ZeroDivisionError, RecursionError):
        raise InventoryError(ErrorCode.INVALID_METADATA) from None


@dataclass(frozen=True)
class FfprobeConfig:
    executable: str | Path = field(default="ffprobe", repr=False)
    timeout_seconds: float = 15.0
    max_response_bytes: int = 1024 * 1024

    def __post_init__(self) -> None:
        if not isinstance(self.executable, (str, Path)) or not str(self.executable) or "\0" in str(self.executable):
            raise ValueError("Invalid executable configuration")
        if isinstance(self.timeout_seconds, bool) or not isinstance(self.timeout_seconds, (int, float)) or not math.isfinite(self.timeout_seconds) or self.timeout_seconds <= 0:
            raise ValueError("Invalid probe timeout")
        if type(self.max_response_bytes) is not int or self.max_response_bytes < 1:
            raise ValueError("Invalid response limit")


class FfprobeInspector:
    def __init__(self, config: FfprobeConfig | None = None, *, runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run):
        self.config = config or FfprobeConfig()
        self._runner = runner

    def inspect(self, source: AuthorizedLocalSource) -> VideoMetadata:
        path = resolve_source(source)
        before = observe_identity(source)
        # Disable stream-info decoding heuristics. Restrict protocols and demuxers
        # to local, self-contained containers (never playlists/image sequences).
        arguments = [
            str(self.config.executable), "-v", "error", "-nofind_stream_info",
            "-protocol_whitelist", "file", "-format_whitelist", "mov,matroska,webm,avi,mpeg,mpegts,ogg,flv",
            "-show_program_version", "-show_entries",
            "program_version=version:format=format_name,duration,size:stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,duration,nb_frames:stream_disposition=default,attached_pic",
            "-of", "json", "-i", str(path),
        ]
        environment = os.environ.copy()
        environment.pop("FFREPORT", None)  # Prevent inherited native file-report logging.
        try:
            result = self._runner(arguments, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8", errors="strict", check=False, timeout=self.config.timeout_seconds, shell=False, env=environment)
        except FileNotFoundError:
            raise InventoryError(ErrorCode.PROBE_MISSING) from None
        except subprocess.TimeoutExpired:
            raise InventoryError(ErrorCode.PROBE_TIMEOUT) from None
        except (OSError, UnicodeError, subprocess.SubprocessError):
            raise InventoryError(ErrorCode.PROBE_FAILED) from None
        if result.returncode != 0:
            raise InventoryError(ErrorCode.PROBE_FAILED)
        if not isinstance(result.stdout, str):
            raise InventoryError(ErrorCode.INVALID_METADATA)
        try:
            if len(result.stdout.encode("utf-8")) > self.config.max_response_bytes:
                raise InventoryError(ErrorCode.INVALID_METADATA)
        except UnicodeError:
            raise InventoryError(ErrorCode.INVALID_METADATA) from None
        metadata = parse_video_metadata(result.stdout)
        if observe_identity(source) != before:
            raise InventoryError(ErrorCode.SOURCE_CHANGED)
        if metadata.file_size_bytes is not None and metadata.file_size_bytes != before.size_bytes:
            raise InventoryError(ErrorCode.INVALID_METADATA)
        return metadata
