"""FR-EVT-003: bounded existing-image indexing; PTS is never camera time."""

from dataclasses import dataclass
import csv
import hashlib
import io
from pathlib import Path, PurePosixPath, PureWindowsPath

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.events.models import EventError, ObservationTime, digest
from baufortschritt.ingestion.fingerprint import fingerprint_file, resolve_source
from baufortschritt.ingestion.models import AuthorizedLocalSource
from baufortschritt.ingestion.errors import InventoryError

MAX_ROWS = 50_000
MAX_CSV_BYTES = 16*1024*1024
MAX_IMAGE_BYTES = 32*1024*1024
MAX_IMAGE_PIXELS = 24_000_000


def relative_name(value: str) -> str:
    if not isinstance(value, str) or not value or len(value) > 1024 or '\\' in value or ':' in value or any(ord(c) < 32 for c in value):
        raise EventError('unsafe_image_reference')
    path = PurePosixPath(value)
    if path.is_absolute() or PureWindowsPath(value).is_absolute() or '..' in path.parts or '.' in value.split('/') or value != path.as_posix():
        raise EventError('unsafe_image_reference')
    return value


def csv_rows(path: Path):
    try:
        with path.open('rb') as handle:
            raw = handle.read(MAX_CSV_BYTES+1)
        if len(raw) > MAX_CSV_BYTES:
            raise ValueError()
        reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig')))
        if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError()
        rows = []
        for row in reader:
            if len(rows) >= MAX_ROWS or None in row or any(v is None or len(v) > 4096 for v in row.values()):
                raise ValueError()
            rows.append(row)
        if not rows:
            raise ValueError()
        return rows, hashlib.sha256(raw).hexdigest()
    except (OSError, ValueError, UnicodeError, csv.Error):
        raise EventError('invalid_csv_index') from None


@dataclass(frozen=True)
class ArchiveEntry:
    frame_id: str
    relative_file: str
    time: ObservationTime
    capture_group: str | None = None
    visibility_reviewed: bool = False
    source_order: int | None = None
    pts: int | None = None
    time_base_num: int | None = None
    time_base_den: int | None = None
    pts_seconds: str | None = None
    width: int | None = None
    height: int | None = None


def reviewed_dates(path: Path, timezone: str):
    rows, sha = csv_rows(path)
    values = {}
    allowed = {'image_ref', 'date', 'hour', 'exact_timestamp', 'review_reference', 'capture_group',
               'visibility_reviewed', 'source_order', 'unresolved_candidate'}
    try:
        for row in rows:
            if set(row)-allowed or not {'image_ref', 'date', 'review_reference'} <= row.keys():
                raise ValueError()
            name = relative_name(row['image_ref'])
            if name in values:
                raise ValueError()
            ref = row['review_reference'] or None
            if ref:
                validate_identifier(ref)
            group = row.get('capture_group') or None
            if group:
                validate_identifier(group)
            visible = row.get('visibility_reviewed', '')
            if visible not in {'', 'true', 'false'}:
                raise ValueError()
            order = int(row['source_order']) if row.get('source_order') else None
            if order is not None and order < 0:
                raise ValueError()
            values[name] = dict(time=ObservationTime(timezone, row['date'] or None,
                int(row['hour']) if row.get('hour') else None, row.get('exact_timestamp') or None,
                'reviewed_exact' if row.get('exact_timestamp') else 'reviewed_mapping' if row['date'] else 'unknown',
                ref, row.get('unresolved_candidate') or None), capture_group=group,
                visibility_reviewed=visible == 'true', source_order=order)
    except (ValueError, TypeError):
        raise EventError('invalid_reviewed_date_index') from None
    return values, sha


def read_archive(index: Path | None, dates: Path, timezone: str):
    mappings, dates_sha = reviewed_dates(dates, timezone)
    entries = []
    if index is None:
        for number, (relative, mapping) in enumerate(mappings.items(), 1):
            entries.append(ArchiveEntry(f'image-{number}', relative, **mapping))
        return entries, digest(sorted(mappings)), dates_sha
    rows, index_sha = csv_rows(index)
    seen = set()
    names = set()
    required = {'frame_id', 'filename', 'pts', 'time_base_num', 'time_base_den', 'pts_seconds', 'width', 'height'}
    try:
        for row in rows:
            if set(row) != required:
                raise ValueError()
            validate_identifier(row['frame_id'])
            name = relative_name(row['filename'])
            if row['frame_id'] in seen or name in names:
                raise ValueError()
            seen.add(row['frame_id']); names.add(name)
            pts = int(row['pts']) if row['pts'] else None
            num = int(row['time_base_num']) if row['time_base_num'] else None
            den = int(row['time_base_den']) if row['time_base_den'] else None
            if (num is None) != (den is None) or (num is not None and (num <= 0 or den <= 0)):
                raise ValueError()
            width, height = int(row['width']), int(row['height'])
            if min(width, height) <= 0 or width*height > MAX_IMAGE_PIXELS:
                raise ValueError()
            seconds = row['pts_seconds'] or None
            if seconds is not None:
                from decimal import Decimal
                if not Decimal(seconds).is_finite():
                    raise ValueError()
            mapping = mappings.get(name, dict(time=ObservationTime(timezone)))
            entries.append(ArchiveEntry(row['frame_id'], name, **mapping, pts=pts,
                time_base_num=num, time_base_den=den, pts_seconds=seconds, width=width, height=height))
        if set(mappings)-names:
            raise ValueError()
    except (ValueError, TypeError, ArithmeticError):
        raise EventError('invalid_frame_index') from None
    return entries, index_sha, dates_sha


def image_bytes(root: Path, relative: str):
    """Use shared bounded integrity checks; return immutable encoded bytes/hash."""
    try:
        name = relative_name(relative)
        source = AuthorizedLocalSource(root, Path(name))
        path = resolve_source(source)
        if path.suffix.lower() not in {'.png', '.jpg', '.jpeg'}:
            raise EventError('unsupported_image_type')
        if path.stat().st_size > MAX_IMAGE_BYTES:
            raise EventError('image_limit_exceeded')
        before = fingerprint_file(source)
        with path.open('rb') as stream:
            raw = stream.read(MAX_IMAGE_BYTES+1)
        after = fingerprint_file(source)
        if before != after or len(raw) != before.content.size_bytes or hashlib.sha256(raw).hexdigest() != before.content.sha256:
            raise EventError('image_changed')
        return raw, before.content.sha256
    except (OSError, InventoryError):
        raise EventError('image_unavailable_or_unsafe') from None


def decode_image(raw: bytes):
    try:
        # Inspect header dimensions before native allocation; in-process limits
        # are not a hostile-code sandbox or a hard C allocation/time guarantee.
        from PIL import Image
        import cv2
        import numpy as np
        with Image.open(io.BytesIO(raw)) as header:
            w, h = header.size
            if min(w, h) <= 0 or w*h > MAX_IMAGE_PIXELS:
                raise EventError('image_limit_exceeded')
        bgr = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR | cv2.IMREAD_IGNORE_ORIENTATION)
        if bgr is None or bgr.shape[:2] != (h, w):
            raise EventError('image_decode_failed')
        return cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    except EventError:
        raise
    except Exception:
        raise EventError('image_decode_failed') from None
