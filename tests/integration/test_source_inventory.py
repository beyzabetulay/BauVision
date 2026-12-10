"""FR-INV-001/003, NFR-EXT-001: native metadata and isolated engine contracts."""

import shutil
import subprocess
import sys

import pytest

from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion import AuthorizedLocalSource, SourceInventory

pytestmark = pytest.mark.integration


@pytest.mark.parametrize(('extension', 'codec'), [('mp4', 'mpeg4'), ('webm', 'libvpx-vp9')])
def test_native_synthetic_video_registration(tmp_path, repository_root, extension, codec):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
        pytest.skip('Already-installed FFmpeg and ffprobe required for synthetic integration')
    path = tmp_path / f'synthetic.{extension}'
    result = subprocess.run([
        'ffmpeg', '-nostdin', '-hide_banner', '-loglevel', 'error', '-f', 'lavfi',
        '-i', 'color=c=black:s=320x120:r=30000/1001', '-frames:v', '6',
        '-c:v', codec, '-threads', '1', str(path),
    ], capture_output=True, timeout=20, check=False)
    assert result.returncode == 0, 'Synthetic FFmpeg fixture generation failed'
    before = path.read_bytes()
    profile = load_camera_profile(repository_root / 'configs/profiles/synthetic-camera.toml')
    registration = SourceInventory().register(AuthorizedLocalSource(tmp_path, path), project_id=profile.project_id, camera_id=profile.camera_id, profile=profile).registration
    assert registration.metadata.width in (None, 320) and registration.metadata.height in (None, 120)
    if extension == 'webm':
        assert registration.metadata.width == 320 and registration.metadata.height == 120
    assert registration.metadata.codec == ('mpeg4' if extension == 'mp4' else 'vp9')
    assert registration.metadata.file_size_bytes == len(before)
    assert registration.metadata.inspector_version
    if extension == 'mp4':
        assert registration.metadata.declared_frame_count == 6
    assert path.read_bytes() == before


def test_inventory_works_with_optional_stack_and_native_execution_blocked(tmp_path, repository_root):
    script = '''
import importlib.abc
from pathlib import Path
import sys
class Block(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split('.')[0] in {'fastapi','sqlalchemy','alembic','cv2','skimage','numpy','pytesseract','backend','frontend','experiments'}:
            raise RuntimeError('Forbidden dependency')
sys.meta_path.insert(0, Block())
sys.path.insert(0, sys.argv[1])
from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion import AuthorizedLocalSource, SourceInventory
class NoNative:
    def inspect(self, source): raise AssertionError('No native executable allowed')
root = Path.cwd()
archive = root / 'synthetic.zip'
archive.write_bytes(b'synthetic archive-domain fixture')
profile = load_camera_profile(Path(sys.argv[2]))
result = SourceInventory(NoNative()).register(AuthorizedLocalSource(root, archive), project_id=profile.project_id, camera_id=profile.camera_id, profile=profile)
assert result.registration.metadata is None
'''
    result = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(repository_root / 'src'), str(repository_root / 'configs/profiles/synthetic-camera.toml')], cwd=tmp_path, capture_output=True, text=True, timeout=15, check=False)
    assert result.returncode == 0, result.stderr
