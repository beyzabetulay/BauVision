"""FR-VID-005: opt-in selected PNGs and provenance, never a production dataset."""

import json
from pathlib import Path
import struct
import zlib

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.frames import DecodedFrame


class DiagnosticFrameExporter:
    """Use as a context manager/consumer with a new explicitly authorized directory.

    Failures can leave visibly incomplete diagnostics; no dataset publication or
    rollback is implied. Existing directories/files are never reused or overwritten.
    """

    def __init__(self, output_directory: Path, ordinals: frozenset[int], *, max_bytes: int = 64 * 1024 * 1024):
        if not isinstance(output_directory, Path) or not isinstance(ordinals, frozenset) or not 1 <= len(ordinals) <= 1000:
            raise ValueError("Explicit output directory and 1–1000 ordinals required")
        if any(type(value) is not int or value < 1 for value in ordinals) or type(max_bytes) is not int or max_bytes < 1:
            raise ValueError("Invalid diagnostic limits")
        self._directory, self._ordinals, self._max_bytes = output_directory, ordinals, max_bytes
        self._written = 0
        self._scope = None
        self._manifest = None

    def __enter__(self) -> "DiagnosticFrameExporter":
        if self._manifest is not None:
            raise InventoryError(ErrorCode.EXPORT_FAILED)
        try:
            self._directory.mkdir(exist_ok=False)
            self._manifest = (self._directory / "diagnostic-manifest.jsonl").open("x", encoding="utf-8")
            self._manifest.write('{"kind":"diagnostic_only","version":1,"capture_timestamp":null}\n')
            self._manifest.flush()
        except OSError:
            if self._manifest is not None:
                try:
                    self._manifest.close()
                except OSError:
                    pass
            raise InventoryError(ErrorCode.EXPORT_FAILED) from None
        return self

    def __exit__(self, *_args) -> None:
        if self._manifest is not None:
            try:
                self._manifest.close()
            except OSError:
                raise InventoryError(ErrorCode.EXPORT_FAILED) from None

    def __call__(self, frame: DecodedFrame) -> None:
        if self._manifest is None or self._manifest.closed:
            raise InventoryError(ErrorCode.EXPORT_FAILED)
        if frame.provenance.ordinal not in self._ordinals:
            return
        scope = (frame.provenance.source_id, frame.provenance.content, frame.provenance.project_id,
                 frame.provenance.camera_id, frame.provenance.stream_index)
        if self._scope is not None and self._scope != scope:
            raise InventoryError(ErrorCode.EXPORT_FAILED)
        self._scope = scope
        name = f"frame_{frame.provenance.ordinal:08d}.png"
        try:
            with (self._directory / name).open("xb") as target:
                def write(data: bytes) -> None:
                    if self._written + len(data) > self._max_bytes:
                        raise InventoryError(ErrorCode.EXPORT_FAILED)
                    target.write(data)
                    self._written += len(data)

                def chunk(kind: bytes, data: bytes) -> None:
                    write(struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data)))

                write(b"\x89PNG\r\n\x1a\n")
                chunk(b"IHDR", struct.pack(">IIBBBBB", frame.image.width, frame.image.height, 8, 2, 0, 0, 0))
                compressor = zlib.compressobj()
                stride = frame.image.width * 3
                for row in range(frame.image.height):
                    packed = compressor.compress(b"\0" + frame.image.pixels[row * stride:(row + 1) * stride])
                    if packed:
                        chunk(b"IDAT", packed)
                chunk(b"IDAT", compressor.flush())
                chunk(b"IEND", b"")
            base = frame.image.time_base
            relative = frame.video_relative_seconds
            record = {
                "file": name, "ordinal": frame.provenance.ordinal,
                "source_id": frame.provenance.source_id, "sha256": frame.provenance.content.sha256,
                "size_bytes": frame.provenance.content.size_bytes,
                "project_id": frame.provenance.project_id, "camera_id": frame.provenance.camera_id,
                "stream_index": frame.provenance.stream_index, "pts": frame.image.pts,
                "time_base": None if base is None else [base.numerator, base.denominator],
                "video_relative_seconds": None if relative is None else [relative.numerator, relative.denominator],
                "width": frame.image.width, "height": frame.image.height,
                "pixel_format": "rgb24", "channel_order": "RGB",
                "rotation_ccw_degrees": frame.image.rotation_ccw_degrees, "capture_timestamp": None,
                "display_matrix": frame.image.display_matrix,
            }
            self._manifest.write(json.dumps(record, sort_keys=True) + "\n")
            self._manifest.flush()
        except OSError:
            raise InventoryError(ErrorCode.EXPORT_FAILED) from None
