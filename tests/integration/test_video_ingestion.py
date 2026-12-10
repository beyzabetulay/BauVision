"""FR-VID-001–005: native synthetic decoding, pixels and rational timeline evidence."""

from dataclasses import replace
from fractions import Fraction
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import zlib

import pytest

from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion import AuthorizedLocalSource, SourceInventory, VideoMetadata, ErrorCode, InventoryError
from baufortschritt.ingestion.decoder import DecodeLimits
from baufortschritt.ingestion.diagnostic import DiagnosticFrameExporter
from baufortschritt.ingestion.progress import CancellationToken, ProcessingState, VideoWarning
from baufortschritt.ingestion.video import VideoIngestor

pytestmark = pytest.mark.integration
COLORS = [(240,16,16), (16,224,16), (16,16,240), (16,16,240), (224,224,16), (128,128,128)]
WIDTH, HEIGHT = 34, 18  # RGB rows require native padding: 102 != aligned stride.


def native(arguments, *, input=None):
    environment = dict(os.environ)
    environment.pop('FFREPORT', None)
    result = subprocess.run(arguments, input=input, capture_output=True, timeout=20, env=environment)
    assert result.returncode == 0, 'Synthetic native fixture command failed'
    return result


@pytest.fixture
def media(tmp_path, repository_root):
    pytest.importorskip('av', reason='Approved optional video dependency required')
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('Already-installed FFmpeg/ffprobe required; no downloads')
    payload = b''.join(bytes(color) * (WIDTH * HEIGHT) for color in COLORS)
    def create(name, *, vfr=False):
        path = tmp_path / name
        arguments = ['ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo',
            '-pixel_format', 'rgb24', '-video_size', f'{WIDTH}x{HEIGHT}', '-framerate', '5', '-i', 'pipe:0', '-an']
        if vfr:
            arguments += ['-vf', r'settb=1/1000,setpts=if(eq(N\,0)\,0\,if(eq(N\,1)\,40\,if(eq(N\,2)\,160\,if(eq(N\,3)\,240\,if(eq(N\,4)\,440\,600)))))',
                          '-fps_mode', 'passthrough', '-enc_time_base', '1:1000']
        if path.suffix == '.mp4':
            arguments += ['-c:v', 'libx264', '-bf', '2', '-g', '50', '-sc_threshold', '0', '-b_strategy', '0', '-movflags', '+faststart']
        else:
            arguments += ['-c:v', 'libvpx-vp9', '-lossless', '1']
        arguments += ['-pix_fmt', 'yuv420p', '-threads', '1', str(path)]
        native(arguments, input=payload)
        return path
    profile = load_camera_profile(repository_root / 'configs/profiles/synthetic-camera.toml')
    def register(path, inspector=None):
        source = AuthorizedLocalSource(tmp_path, path)
        registration = SourceInventory(inspector).register(source, project_id=profile.project_id,
            camera_id=profile.camera_id, profile=profile).registration
        return source, registration
    return create, register


@pytest.mark.parametrize('extension', ['mp4', 'webm'])
def test_native_cfr_pixels_frame_correspondence_and_flush(media, extension):
    create, register = media
    path = create('ordered.' + extension)
    original = path.read_bytes()
    source, registration = register(path)
    frames, progress = [], []
    result = VideoIngestor().run(source, registration, frames.append, on_progress=progress.append)
    assert result.progress.state == ProcessingState.COMPLETED, result
    assert result.progress.decoded_frames == result.progress.delivered_frames == len(COLORS)
    assert result.decoder.name == 'pyav' and result.decoder.libraries
    assert [frame.provenance.ordinal for frame in frames] == list(range(1,7))
    assert [frame.video_relative_seconds for frame in frames] == [Fraction(n,5) for n in range(6)]
    for frame, color in zip(frames, COLORS, strict=True):
        assert frame.image.width == WIDTH and frame.image.height == HEIGHT
        assert len(frame.image.pixels) == WIDTH * HEIGHT * 3
        for offset in [0, (WIDTH * HEIGHT - 1) * 3]:
            assert all(abs(actual - expected) <= 8 for actual, expected in zip(frame.image.pixels[offset:offset+3], color, strict=True))
        assert frame.provenance.source_id == registration.source_id
        assert frame.provenance.content == registration.file.content
        assert frame.provenance.project_id == registration.project_id
        assert frame.provenance.camera_id == registration.camera_id
        assert frame.provenance.stream_index == registration.metadata.stream_index
        assert frame.image.rotation_ccw_degrees == 0
    assert frames[2].image.pixels == frames[3].image.pixels  # repeated visual frames preserved
    assert frames[0].image.pixels != frames[-1].image.pixels  # buffers survive cleanup
    assert path.read_bytes() == original
    if extension == 'mp4':
        assert result.declared_count_matched and result.progress.declared_total_frames == 6
        # Independent packet facts confirm this exercises reordered H.264, not only CFR.
        facts = json.loads(native(['ffprobe','-v','error','-select_streams','v:0','-show_packets',
            '-show_entries','packet=pts,dts','-of','json',str(path)]).stdout)
        assert any(p['pts'] != p['dts'] for p in facts['packets'])
    else:
        assert result.progress.declared_total_frames is None
        assert VideoWarning.UNVERIFIED_COVERAGE in result.warnings


@pytest.mark.parametrize('extension', ['mp4','webm'])
def test_native_vfr_does_not_resample_or_invent_frames(media, extension):
    create, register = media
    path = create('variable.' + extension, vfr=True)
    source, registration = register(path)
    frames = []
    result = VideoIngestor().run(source, registration, frames.append)
    assert result.progress.state == ProcessingState.COMPLETED, result
    expected = [Fraction(ms,1000) for ms in [0,40,160,240,440,600]]
    assert [frame.video_relative_seconds for frame in frames] == expected
    assert len(frames) == len(COLORS)
    # Independent ffprobe frame metadata must agree with each same-frame PyAV PTS.
    facts = json.loads(native(['ffprobe','-v','error','-select_streams','v:0','-show_frames',
        '-show_streams','-show_entries','frame=pts:stream=time_base','-of','json',str(path)]).stdout)
    base = Fraction(facts['streams'][0]['time_base'])
    assert [frame.image.presentation_seconds for frame in frames] == [int(item['pts']) * base for item in facts['frames']]
    for frame, color in zip(frames, COLORS, strict=True):
        assert all(abs(a-b) <= 8 for a,b in zip(frame.image.pixels[:3], color, strict=True))


def test_native_multiple_streams_follow_inventory_policy(media, tmp_path):
    _, register = media
    path = tmp_path / 'multiple.mp4'
    native(['ffmpeg','-nostdin','-hide_banner','-loglevel','error',
        '-f','lavfi','-i','color=red:s=34x18:r=5', '-f','lavfi','-i','color=blue:s=34x18:r=5',
        '-t','0.6','-map','0:v','-map','1:v','-disposition:v:0','0','-disposition:v:1','default',
        '-c:v','libx264','-threads','1',str(path)])
    source, registration = register(path)
    assert registration.metadata.stream_index == 1
    frames = []
    result = VideoIngestor().run(source, registration, frames.append)
    assert result.progress.state == ProcessingState.COMPLETED and len(frames) == 3
    assert all(f.provenance.stream_index == 1 and f.image.pixels[2] > 220 and f.image.pixels[0] < 20 for f in frames)
    wrong = replace(registration, metadata=replace(registration.metadata, stream_index=0))
    assert VideoIngestor().run(source, wrong, lambda f: None).error_code == ErrorCode.STREAM_MISMATCH


def test_native_rotation_is_a_hint_and_pixels_stay_in_coded_orientation(media, tmp_path):
    create, register = media
    source_path = create('coded.mp4')
    rotated = tmp_path / 'display-rotation.mp4'
    native(['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-display_rotation','90','-i',str(source_path),
        '-c','copy',str(rotated)])
    source, registration = register(rotated)
    frames = []
    result = VideoIngestor().run(source, registration, frames.append)
    assert result.progress.state == ProcessingState.COMPLETED
    assert frames[0].image.width == WIDTH and frames[0].image.height == HEIGHT
    assert frames[0].image.rotation_ccw_degrees == 90
    assert frames[0].image.display_matrix is not None


def test_native_invalid_truncated_and_packet_resource_failures(media, tmp_path):
    create, register = media
    path = create('truncated.mp4')
    payload = path.read_bytes()
    path.write_bytes(payload[:-100])
    # Header still describes original frames: do not confuse registration with decoding validity.
    source, registration = register(path)
    result = VideoIngestor().run(source, registration, lambda f: None)
    assert result.progress.state == ProcessingState.FAILED
    assert result.error_code == ErrorCode.CORRUPT_MEDIA
    invalid = tmp_path / 'invalid.mp4'
    invalid.write_bytes(b'synthetic invalid container')
    class HeaderOnly:
        def inspect(self, source): return VideoMetadata(stream_index=0)
    source, registration = register(invalid, HeaderOnly())
    result = VideoIngestor().run(source, registration, lambda f: None)
    assert result.progress.state == ProcessingState.FAILED and result.error_code == ErrorCode.CORRUPT_MEDIA
    valid = create('limited.mp4')
    source, registration = register(valid)
    assert VideoIngestor(limits=DecodeLimits(max_packet_bytes=1)).run(source, registration, lambda f: None).error_code == ErrorCode.RESOURCE_LIMIT
    assert VideoIngestor(limits=DecodeLimits(max_frame_bytes=32)).run(source, registration, lambda f: None).error_code == ErrorCode.RESOURCE_LIMIT


def test_native_cancellation_consumer_failure_and_diagnostic_export(media, tmp_path):
    create, register = media
    source, registration = register(create('diagnostic.mp4'))
    token = CancellationToken()
    def cancel(frame): token.cancel()
    cancelled = VideoIngestor().run(source, registration, cancel, cancellation=token)
    assert cancelled.progress.state == ProcessingState.CANCELLED and cancelled.progress.delivered_frames == 1
    def fail(frame): raise RuntimeError('private company path should not escape')
    failed = VideoIngestor().run(source, registration, fail)
    assert failed.error_code == ErrorCode.CONSUMER_FAILED and 'private' not in repr(failed)
    directory = tmp_path / 'diagnostics'
    with DiagnosticFrameExporter(directory, frozenset({1,4})) as export:
        result = VideoIngestor().run(source, registration, export)
    assert result.progress.state == ProcessingState.COMPLETED
    assert sorted(p.name for p in directory.iterdir()) == ['diagnostic-manifest.jsonl','frame_00000001.png','frame_00000004.png']
    manifest = [json.loads(line) for line in (directory/'diagnostic-manifest.jsonl').read_text().splitlines()]
    assert manifest[0]['kind'] == 'diagnostic_only'
    assert [row['ordinal'] for row in manifest[1:]] == [1,4]
    assert manifest[1]['source_id'] == registration.source_id and manifest[1]['capture_timestamp'] is None
    assert str(tmp_path) not in repr(manifest)
    # Parse PNG chunks/CRC and decompress actual RGB content independently of exporter.
    content = (directory/'frame_00000001.png').read_bytes()
    assert content[:8] == b'\x89PNG\r\n\x1a\n'
    offset, compressed = 8, b''
    while offset < len(content):
        length = struct.unpack('>I',content[offset:offset+4])[0]
        kind = content[offset+4:offset+8]
        data = content[offset+8:offset+8+length]
        assert zlib.crc32(kind+data) == struct.unpack('>I',content[offset+8+length:offset+12+length])[0]
        if kind == b'IDAT': compressed += data
        offset += 12+length
    rows = zlib.decompress(compressed)
    assert len(rows) == HEIGHT * (WIDTH * 3 + 1)
    assert rows[0] == 0 and all(abs(a-b) <= 8 for a,b in zip(rows[1:4],COLORS[0],strict=True))
    before = (directory/'frame_00000001.png').read_bytes()
    with pytest.raises(InventoryError) as error:
        with DiagnosticFrameExporter(directory, frozenset({1})): pass
    assert error.value.code == ErrorCode.EXPORT_FAILED
    assert (directory/'frame_00000001.png').read_bytes() == before


def test_video_contracts_import_without_optional_stack(tmp_path, repository_root):
    script = '''
import importlib.abc
import sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'av','numpy','cv2','fastapi','sqlalchemy','alembic','pytesseract','skimage','backend','frontend','experiments'}:
            raise RuntimeError('Forbidden dependency')
sys.meta_path.insert(0,Block())
sys.path.insert(0,sys.argv[1])
from baufortschritt.ingestion.video import VideoIngestor
from baufortschritt.ingestion.frames import FrameData
from baufortschritt.ingestion.diagnostic import DiagnosticFrameExporter
assert FrameData(1,1,b'123').presentation_seconds is None
VideoIngestor()
'''
    result = subprocess.run([sys.executable,'-I','-B','-c',script,str(repository_root/'src')],
        cwd=tmp_path,capture_output=True,text=True,timeout=10)
    assert result.returncode == 0, result.stderr
