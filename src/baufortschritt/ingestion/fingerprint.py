"""Read-only, bounded source fingerprinting inside a caller-authorized root."""

import hashlib
import os
from pathlib import Path
import stat
from collections.abc import Callable

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.models import AuthorizedLocalSource, ContentFingerprint, FileIdentity, FingerprintedFile

DEFAULT_CHUNK_BYTES = 1024 * 1024
MAX_CHUNK_BYTES = 16 * 1024 * 1024


def resolve_source(source: AuthorizedLocalSource) -> Path:
    if not isinstance(source, AuthorizedLocalSource):
        raise InventoryError(ErrorCode.INVALID_SOURCE)
    try:
        root = source.root.resolve(strict=True)
        if not root.is_dir():
            raise InventoryError(ErrorCode.INVALID_SOURCE)
        candidate = source.path if source.path.is_absolute() else root / source.path
        # Reject lexical escapes before resolving symlinks or opening the file.
        candidate = Path(os.path.abspath(candidate))
        if not candidate.is_relative_to(root):
            raise InventoryError(ErrorCode.OUTSIDE_ROOT)
        resolved = candidate.resolve(strict=True)
        if not resolved.is_relative_to(root):
            raise InventoryError(ErrorCode.OUTSIDE_ROOT)
        if not stat.S_ISREG(resolved.stat().st_mode):
            raise InventoryError(ErrorCode.INVALID_SOURCE)
        return resolved
    except (OSError, RuntimeError):
        raise InventoryError(ErrorCode.UNREADABLE) from None


def identity_from_stat(value: os.stat_result) -> FileIdentity:
    if not stat.S_ISREG(value.st_mode):
        raise InventoryError(ErrorCode.INVALID_SOURCE)
    return FileIdentity(value.st_dev, value.st_ino, value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def observe_identity(source: AuthorizedLocalSource) -> FileIdentity:
    try:
        return identity_from_stat(resolve_source(source).stat())
    except OSError:
        raise InventoryError(ErrorCode.UNREADABLE) from None


def fingerprint_file(
    source: AuthorizedLocalSource, *, chunk_bytes: int = DEFAULT_CHUNK_BYTES,
    cancelled: Callable[[], bool] | None = None,
) -> FingerprintedFile:
    if type(chunk_bytes) is not int or not 1 <= chunk_bytes <= MAX_CHUNK_BYTES:
        raise ValueError("Invalid hashing chunk size")
    path = resolve_source(source)
    try:
        expected = identity_from_stat(path.stat())
        flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        descriptor = os.open(path, flags)
        with os.fdopen(descriptor, "rb") as stream:
            before = identity_from_stat(os.fstat(stream.fileno()))
            if before != expected:
                raise InventoryError(ErrorCode.SOURCE_CHANGED)
            digest = hashlib.sha256()
            read_bytes = 0
            while True:
                if cancelled is not None and cancelled():
                    raise InventoryError(ErrorCode.CANCELLED)
                chunk = stream.read(chunk_bytes)
                if not chunk:
                    break
                digest.update(chunk)
                read_bytes += len(chunk)
                if read_bytes > before.size_bytes:
                    raise InventoryError(ErrorCode.SOURCE_CHANGED)
            after = identity_from_stat(os.fstat(stream.fileno()))
        current = observe_identity(source)
        if before != after or before != current or read_bytes != before.size_bytes:
            raise InventoryError(ErrorCode.SOURCE_CHANGED)
        return FingerprintedFile(ContentFingerprint(digest.hexdigest(), read_bytes), before)
    except OSError:
        raise InventoryError(ErrorCode.UNREADABLE) from None
