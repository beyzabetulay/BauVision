"""FR-INV-002 / FR-ING-008 / NFR-FILE-001: bounded, read-only source access."""

import hashlib
import os

import pytest

from baufortschritt.ingestion import fingerprint as module
from baufortschritt.ingestion import AuthorizedLocalSource, ErrorCode, InventoryError, fingerprint_file


def test_equal_and_different_content_and_empty_file(local_source, tmp_path):
    first = fingerprint_file(local_source)
    assert first.content.sha256 == hashlib.sha256(local_source.path.read_bytes()).hexdigest()
    copy = tmp_path / "copy.mp4"
    copy.write_bytes(local_source.path.read_bytes())
    assert fingerprint_file(AuthorizedLocalSource(tmp_path, copy)).content == first.content
    copy.write_bytes(b"different content")
    assert fingerprint_file(AuthorizedLocalSource(tmp_path, copy)).content != first.content
    copy.write_bytes(b"")
    empty = fingerprint_file(AuthorizedLocalSource(tmp_path, copy))
    assert empty.content.size_bytes == 0
    assert empty.content.sha256 == hashlib.sha256(b"").hexdigest()
    assert first == fingerprint_file(local_source)
    assert str(tmp_path) not in repr(local_source)


def test_streaming_reads_are_bounded(local_source, monkeypatch):
    local_source.path.write_bytes(b"synthetic" * 400_000)
    original = os.fdopen
    calls = []

    class Reader:
        def __init__(self, descriptor): self.stream = original(descriptor, "rb")
        def __enter__(self): return self
        def __exit__(self, *args): self.stream.close()
        def fileno(self): return self.stream.fileno()
        def read(self, size):
            calls.append(size)
            assert 0 < size <= 65536
            return self.stream.read(size)

    monkeypatch.setattr(module.os, "fdopen", lambda descriptor, _mode: Reader(descriptor))
    result = fingerprint_file(local_source, chunk_bytes=65536)
    assert len(calls) > 40
    assert result.content.size_bytes == 3_600_000


@pytest.mark.parametrize("size", [0, -1, True, 1.5, 16 * 1024 * 1024 + 1])
def test_invalid_chunk_size(local_source, size):
    with pytest.raises(ValueError):
        fingerprint_file(local_source, chunk_bytes=size)


def test_mutation_during_hash_is_rejected(local_source, monkeypatch):
    original = os.fdopen

    class Reader:
        changed = False
        def __init__(self, descriptor): self.stream = original(descriptor, "rb")
        def __enter__(self): return self
        def __exit__(self, *args): self.stream.close()
        def fileno(self): return self.stream.fileno()
        def read(self, size):
            result = self.stream.read(size)
            if not self.changed:
                self.changed = True
                with local_source.path.open("ab") as target:
                    target.write(b"changed")
            return result

    monkeypatch.setattr(module.os, "fdopen", lambda descriptor, _mode: Reader(descriptor))
    with pytest.raises(InventoryError) as error:
        fingerprint_file(local_source, chunk_bytes=4)
    assert error.value.code == ErrorCode.SOURCE_CHANGED


def test_missing_unreadable_and_nonregular_sources(tmp_path, local_source, monkeypatch):
    for path in [tmp_path / "missing.mp4", tmp_path]:
        with pytest.raises(InventoryError):
            fingerprint_file(AuthorizedLocalSource(tmp_path, path))
    def denied(*args): raise PermissionError("synthetic confidential filename")
    monkeypatch.setattr(module.os, "open", denied)
    with pytest.raises(InventoryError) as error:
        fingerprint_file(local_source)
    assert error.value.code == ErrorCode.UNREADABLE
    assert "confidential" not in str(error.value)
    assert str(tmp_path) not in str(error.value)
    assert error.value.__suppress_context__


def test_root_containment_and_symlink_escape(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    neighbor = tmp_path / "neighbor.mp4"
    neighbor.write_bytes(b"synthetic")
    for path in [neighbor, root / ".." / "neighbor.mp4"]:
        with pytest.raises(InventoryError) as error:
            fingerprint_file(AuthorizedLocalSource(root, path))
        assert error.value.code == ErrorCode.OUTSIDE_ROOT
    link = root / "link.mp4"
    try:
        link.symlink_to(neighbor)
    except OSError:
        pytest.skip("Symlink creation unavailable on this platform")
    with pytest.raises(InventoryError) as error:
        fingerprint_file(AuthorizedLocalSource(root, link))
    assert error.value.code == ErrorCode.OUTSIDE_ROOT


def test_relative_and_explicit_references(local_source):
    relative = AuthorizedLocalSource(local_source.root, local_source.path.relative_to(local_source.root))
    assert fingerprint_file(relative) == fingerprint_file(local_source)
    with pytest.raises(ValueError):
        AuthorizedLocalSource(local_source.root, "https://untrusted.invalid/video.mp4")
