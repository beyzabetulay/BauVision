"""FR-VID-001–004: precise frames, integrity, streaming, cancellation and failures."""

from contextlib import contextmanager
from dataclasses import replace
from fractions import Fraction
import tracemalloc

import pytest

from baufortschritt.ingestion import SourceInventory, ErrorCode, InventoryError
from baufortschritt.ingestion.decoder import DecodeLimits, PyAvDecoder
from baufortschritt.ingestion.frames import DecodedFrame, FrameData, FrameProvenance
from baufortschritt.ingestion.diagnostic import DiagnosticFrameExporter
from baufortschritt.ingestion.progress import CancellationToken, DecoderInfo, ProcessingState, VideoWarning
from baufortschritt.ingestion.video import VideoIngestor
from baufortschritt.ingestion import video as module


@pytest.fixture
def registration(local_source, camera_profile, inspector):
    return SourceInventory(inspector).register(local_source, project_id=camera_profile.project_id,
        camera_id=camera_profile.camera_id, profile=camera_profile).registration


class Decoder:
    def __init__(self, count=3, *, pts=(0, 40, 160), total=None, failure=False, stream_index=0):
        self.count, self.pts, self.declared_frame_count = count, pts, total
        self.failure, self.stream_index = failure, stream_index
        self.info = DecoderInfo('synthetic', '1')
        self.closed = self.iterator_closed = False
        self.open_calls = self.generated = 0

    @contextmanager
    def open(self, file, stream_index, limits):
        self.open_calls += 1
        self.file = file
        try:
            yield self
        finally:
            self.closed = True

    def frames(self):
        try:
            for index in range(self.count):
                self.generated += 1
                yield FrameData(1, 1, bytes([index % 256]) * 3,
                    self.pts[index % len(self.pts)], Fraction(1, 1000))
            if self.failure:
                raise InventoryError(ErrorCode.CORRUPT_MEDIA)
        finally:
            self.iterator_closed = True


def test_streaming_order_provenance_exact_time_and_hash_passes(local_source, registration, monkeypatch):
    decoder = Decoder(total=3)
    frames, progress, hashes = [], [], []
    real = module.fingerprint_file
    def fingerprint(*args, **kwargs):
        hashes.append(True)
        return real(*args, **kwargs)
    monkeypatch.setattr(module, 'fingerprint_file', fingerprint)
    result = VideoIngestor(decoder).run(local_source, registration, frames.append, on_progress=progress.append)
    assert result.progress.state == ProcessingState.COMPLETED
    assert result.declared_count_matched and result.progress.declared_total_frames == 3
    assert len(hashes) == 2
    assert [frame.provenance.ordinal for frame in frames] == [1, 2, 3]
    assert [frame.video_relative_seconds for frame in frames] == [Fraction(0), Fraction(1,25), Fraction(4,25)]
    for frame in frames:
        assert frame.provenance.source_id == registration.source_id
        assert frame.provenance.content == registration.file.content
        assert frame.provenance.project_id == registration.project_id
        assert frame.provenance.camera_id == registration.camera_id
        assert frame.provenance.stream_index == 0
        assert frame.image.channel_order == 'RGB' and frame.image.pixel_format == 'rgb24'
    assert decoder.closed and decoder.iterator_closed and decoder.file.closed
    assert progress[0].state == ProcessingState.RUNNING
    assert progress[-1].state == result.progress.state
    assert progress[-1].delivered_frames == result.progress.delivered_frames
    assert [item.delivered_frames for item in progress] == [0,1,2,3,3]
    assert all(item.elapsed_seconds >= 0 for item in progress)


def test_missing_pts_zero_pts_and_nonmonotonic_timing(local_source, registration):
    frames = []
    result = VideoIngestor(Decoder(count=4, pts=(None, 0, 20, 10))).run(local_source, registration, frames.append)
    assert result.progress.state == ProcessingState.COMPLETED
    assert frames[0].image.pts is None and frames[1].image.pts == 0
    assert frames[1].image.presentation_seconds == 0
    assert all(frame.video_relative_seconds is None for frame in frames)
    assert set(result.warnings) == {VideoWarning.MISSING_TIMING, VideoWarning.NONMONOTONIC_PTS, VideoWarning.UNVERIFIED_COVERAGE}
    assert result.progress.warning_count == 3
    assert result.progress.declared_total_frames is None
    assert not result.declared_count_matched


def test_missing_time_base_is_not_filled_from_fps():
    assert FrameData(1,1,b'123',pts=0).presentation_seconds is None
    assert FrameData(1,1,b'123',pts=0,time_base=Fraction(1,30)).presentation_seconds == 0


def test_negative_pts_is_preserved_and_relative_origin_is_first_frame(local_source, registration):
    frames = []
    result = VideoIngestor(Decoder(pts=(-40,0,40))).run(local_source, registration, frames.append)
    assert result.progress.state == ProcessingState.COMPLETED
    assert frames[0].image.pts == -40 and frames[0].video_relative_seconds == 0
    assert frames[-1].video_relative_seconds == Fraction(2,25)


def test_empty_stream_and_wrong_frame_contract_fail(local_source, registration):
    assert VideoIngestor(Decoder(count=0)).run(local_source, registration, lambda f: None).error_code == ErrorCode.CORRUPT_MEDIA
    class Invalid(Decoder):
        def frames(self): yield object()
    assert VideoIngestor(Invalid()).run(local_source, registration, lambda f: None).error_code == ErrorCode.DECODE_FAILED


def test_archive_is_not_decoded(local_source, registration):
    from baufortschritt.ingestion.models import SourceType
    archive = replace(registration, source_type=SourceType.IMAGE_ARCHIVE, metadata=None)
    decoder = Decoder()
    result = VideoIngestor(decoder).run(local_source, archive, lambda f: None)
    assert result.error_code == ErrorCode.UNSUPPORTED_TYPE and decoder.open_calls == 0


def test_early_cancellation_does_not_open_source_or_decoder(local_source, registration, monkeypatch):
    token = CancellationToken()
    token.cancel()
    def forbidden(*args, **kwargs): raise AssertionError('No hashing when already cancelled')
    monkeypatch.setattr(module, 'fingerprint_file', forbidden)
    decoder = Decoder()
    result = VideoIngestor(decoder).run(local_source, registration, lambda frame: None, cancellation=token)
    assert result.progress.state == ProcessingState.CANCELLED
    assert result.progress.error_count == 0 and result.error_code is None
    assert decoder.open_calls == result.progress.decoded_frames == 0


def test_cancellation_releases_iterator_container_and_file(local_source, registration):
    token, decoder = CancellationToken(), Decoder(count=20)
    frames = []
    def consume(frame):
        frames.append(frame)
        if len(frames) == 2: token.cancel()
    result = VideoIngestor(decoder).run(local_source, registration, consume, cancellation=token)
    assert result.progress.state == ProcessingState.CANCELLED
    assert result.progress.decoded_frames == result.progress.delivered_frames == 2
    assert decoder.generated == 2
    assert decoder.closed and decoder.iterator_closed and decoder.file.closed


@pytest.mark.parametrize(('kind','code','delivered'), [
    ('consumer', ErrorCode.CONSUMER_FAILED, 1), ('decoder', ErrorCode.CORRUPT_MEDIA, 3),
    ('progress', ErrorCode.PROGRESS_FAILED, 1), ('mutate', ErrorCode.SOURCE_CHANGED, 1),
    ('replace', ErrorCode.SOURCE_CHANGED, 1),
])
def test_failures_have_partial_accounting_and_cleanup(local_source, registration, kind, code, delivered):
    decoder = Decoder(failure=kind == 'decoder')
    def consume(frame):
        if kind == 'consumer' and frame.provenance.ordinal == 2:
            raise RuntimeError('private input path and sensitive payload')
        if kind == 'mutate': local_source.path.write_bytes(b'changed source')
        if kind == 'replace':
            replacement = local_source.root / 'replacement.mp4'
            replacement.write_bytes(local_source.path.read_bytes())
            replacement.replace(local_source.path)
    def progress(item):
        if kind == 'progress' and item.delivered_frames > 0:
            raise RuntimeError('private callback details')
    result = VideoIngestor(decoder).run(local_source, registration, consume, on_progress=progress)
    assert result.progress.state == ProcessingState.FAILED
    assert result.error_code == code and result.progress.error_count == 1
    assert result.progress.delivered_frames == delivered
    assert 'private' not in repr(result)
    assert decoder.closed and decoder.iterator_closed and decoder.file.closed


def test_changed_missing_and_denied_source_fail_before_decoder(local_source, registration, monkeypatch):
    decoder = Decoder()
    local_source.path.write_bytes(b'changed since registration')
    result = VideoIngestor(decoder).run(local_source, registration, lambda frame: None)
    assert result.error_code == ErrorCode.SOURCE_MISMATCH and decoder.open_calls == 0
    local_source.path.unlink()
    result = VideoIngestor(decoder).run(local_source, registration, lambda frame: None)
    assert result.error_code == ErrorCode.UNREADABLE
    local_source.path.write_bytes(b'synthetic')
    def denied(*args, **kwargs): raise PermissionError('synthetic private file')
    monkeypatch.setattr(module.os, 'open', denied)
    assert VideoIngestor(decoder).run(local_source, registration, lambda f: None).error_code == ErrorCode.UNREADABLE


@pytest.mark.parametrize('total', [0, 2, 4])
def test_declared_count_mismatch_fails(local_source, registration, total):
    result = VideoIngestor(Decoder(total=total)).run(local_source, registration, lambda frame: None)
    assert result.error_code == ErrorCode.CORRUPT_MEDIA and not result.declared_count_matched


def test_stream_and_header_count_mismatch(local_source, registration):
    decoder = Decoder(stream_index=1)
    assert VideoIngestor(decoder).run(local_source, registration, lambda f: None).error_code == ErrorCode.STREAM_MISMATCH
    assert decoder.closed and decoder.file.closed
    registration = replace(registration, metadata=replace(registration.metadata, declared_frame_count=3))
    assert VideoIngestor(Decoder(total=4)).run(local_source, registration, lambda f: None).error_code == ErrorCode.INVALID_METADATA


def test_resource_limits_and_elapsed_time(local_source, registration, monkeypatch):
    result = VideoIngestor(Decoder(), DecodeLimits(max_frame_bytes=2)).run(local_source, registration, lambda f: None)
    assert result.error_code == ErrorCode.RESOURCE_LIMIT
    assert result.progress.decoded_frames == 1 and result.progress.delivered_frames == 0
    now = [0.0]
    monkeypatch.setattr(module.time, 'monotonic', lambda: now[0])
    def consume(frame): now[0] = 10.0
    decoder = Decoder()
    result = VideoIngestor(decoder, DecodeLimits(max_elapsed_seconds=1)).run(local_source, registration, consume)
    assert result.error_code == ErrorCode.RESOURCE_LIMIT
    assert decoder.closed and decoder.file.closed and result.progress.delivered_frames == 1


def test_bounded_iteration_does_not_accumulate_frames(local_source, registration):
    decoder = Decoder(count=10_000)
    count = [0]
    def consume(frame): count[0] += 1
    tracemalloc.start()
    try:
        result = VideoIngestor(decoder).run(local_source, registration, consume)
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    assert count[0] == 10_000 and result.progress.state == ProcessingState.COMPLETED
    assert peak < 3 * 1024 * 1024  # Python streaming envelope, not a native codec RAM claim.


@pytest.mark.parametrize('changes', [
    {'width':0}, {'height':True}, {'pixels':b'12'}, {'pts':1.5},
    {'time_base':Fraction(0)}, {'rotation_ccw_degrees':181}, {'channel_order':'BGR'},
])
def test_frame_validation(changes):
    with pytest.raises(ValueError):
        FrameData(**{**dict(width=1,height=1,pixels=b'123'), **changes})


@pytest.mark.parametrize('options', [{'max_frame_bytes':0}, {'max_packet_bytes':True}, {'max_elapsed_seconds':float('inf')}])
def test_limit_validation(options):
    with pytest.raises(ValueError): DecodeLimits(**options)


def test_hashing_can_be_cancelled_between_bounded_chunks(local_source):
    from baufortschritt.ingestion.fingerprint import fingerprint_file
    calls = [0]
    def cancelled():
        calls[0] += 1
        return calls[0] == 2
    with pytest.raises(InventoryError) as error:
        fingerprint_file(local_source, chunk_bytes=4, cancelled=cancelled)
    assert error.value.code == ErrorCode.CANCELLED


def test_missing_optional_decoder_is_sanitized(local_source, registration, monkeypatch):
    import builtins
    real_import = builtins.__import__
    def without_av(name, *args, **kwargs):
        if name == 'av': raise ImportError('private dependency path')
        return real_import(name, *args, **kwargs)
    monkeypatch.setattr(builtins, '__import__', without_av)
    result = VideoIngestor(PyAvDecoder()).run(local_source, registration, lambda f: None)
    assert result.error_code == ErrorCode.DECODER_MISSING


def test_diagnostic_limits_duplicate_output_and_closed_consumer(tmp_path, registration):
    frame = DecodedFrame(FrameProvenance.from_registration(registration,1), FrameData(1,1,b'123',pts=0,time_base=Fraction(1,1)), Fraction(0))
    directory = tmp_path / 'selected-diagnostics'
    with DiagnosticFrameExporter(directory, frozenset({1})) as export:
        export(frame)
        original = (directory/'frame_00000001.png').read_bytes()
        with pytest.raises(InventoryError): export(frame)
        assert (directory/'frame_00000001.png').read_bytes() == original
    with pytest.raises(InventoryError): export(frame)
    with DiagnosticFrameExporter(tmp_path/'limited', frozenset({1}), max_bytes=8) as limited:
        with pytest.raises(InventoryError) as error: limited(frame)
        assert error.value.code == ErrorCode.EXPORT_FAILED
    assert len((tmp_path/'limited/diagnostic-manifest.jsonl').read_text().splitlines()) == 1
    with pytest.raises(ValueError): DiagnosticFrameExporter(tmp_path/'bad',frozenset({0}))


def test_native_boundary_uses_opaque_local_input_and_blocks_nested_io(local_source, registration, monkeypatch):
    import sys
    from types import SimpleNamespace
    seen = []
    def open_input(file, **kwargs):
        seen.append(kwargs)
        assert file.name == 'authorized-local-source'
        assert file.read(2) == b'sy'
        for size in (-1, 10**12):
            with pytest.raises(InventoryError) as error:
                file.read(size)
            assert error.value.code == ErrorCode.RESOURCE_LIMIT
        assert kwargs['mode'] == 'r'
        assert kwargs['options']['protocol_whitelist'] == 'file'
        assert not {'hls','concat','image2'}.intersection(kwargs['options']['format_whitelist'].split(','))
        with pytest.raises(InventoryError) as error:
            kwargs['io_open']('https://untrusted.invalid',0,{})
        assert error.value.code == ErrorCode.INVALID_SOURCE
        raise ValueError('private native exception details')
    monkeypatch.setitem(sys.modules,'av',SimpleNamespace(open=open_input,error=SimpleNamespace(FFmpegError=RuntimeError)))
    result = VideoIngestor().run(local_source, registration, lambda f: None)
    assert len(seen) == 1 and result.error_code == ErrorCode.DECODE_FAILED
    assert 'private' not in repr(result)


def test_diagnostic_manifest_startup_failure_closes_handle(tmp_path, monkeypatch):
    from pathlib import Path
    class FullDisk:
        closed = False
        def write(self, text): raise OSError('synthetic private output')
        def close(self): self.closed = True
    manifest = FullDisk()
    monkeypatch.setattr(Path, 'open', lambda *args, **kwargs: manifest)
    with pytest.raises(InventoryError) as error:
        with DiagnosticFrameExporter(tmp_path/'failed-startup',frozenset({1})): pass
    assert error.value.code == ErrorCode.EXPORT_FAILED
    assert manifest.closed


def test_slow_consumer_has_no_implicit_overall_timeout(local_source, registration, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(module.time, 'monotonic', lambda: now[0])
    def consume(frame): now[0] += 400.0
    result = VideoIngestor(Decoder()).run(local_source, registration, consume)
    assert result.progress.state == ProcessingState.COMPLETED
    assert result.progress.consumer_seconds == result.progress.elapsed_seconds == 1200.0
    assert result.progress.decoding_seconds == 0


def test_decode_budget_excludes_consumer_but_remains_enforced(local_source, registration, monkeypatch):
    now = [0.0]
    monkeypatch.setattr(module.time, 'monotonic', lambda: now[0])
    class Slow(Decoder):
        def frames(self):
            for frame in super().frames():
                now[0] += 200.0
                yield frame
    result = VideoIngestor(Slow()).run(local_source, registration, lambda f: None)
    assert result.error_code == ErrorCode.RESOURCE_LIMIT
    assert result.progress.decoding_seconds == 400.0
    assert result.progress.consumer_seconds == 0


def test_typed_consumer_cancellation_cannot_be_reported_as_success(local_source,registration):
    decoder=Decoder()
    def consume(frame): raise InventoryError(ErrorCode.CANCELLED)
    result=VideoIngestor(decoder).run(local_source,registration,consume)
    assert result.progress.state==ProcessingState.CANCELLED
    assert result.progress.delivered_frames==0 and decoder.closed and decoder.file.closed
