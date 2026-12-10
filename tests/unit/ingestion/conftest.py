import pytest

from baufortschritt.core.config import load_camera_profile
from baufortschritt.ingestion.models import AuthorizedLocalSource, VideoMetadata


@pytest.fixture
def camera_profile(profile_path):
    return load_camera_profile(profile_path)


@pytest.fixture
def local_source(tmp_path):
    path = tmp_path / "synthetic clip ü.mp4"
    path.write_bytes(b"synthetic video content")
    return AuthorizedLocalSource(tmp_path, path)


@pytest.fixture
def metadata_document():
    return {
        "format": {"format_name": "matroska,webm", "duration": "1.234567890123456789", "size": "20"},
        "streams": [{"index": 0, "codec_type": "video", "codec_name": "vp9", "width": 640, "height": 360,
                     "r_frame_rate": "30000/1001", "avg_frame_rate": "24000/1001", "nb_frames": "N/A"}],
    }


@pytest.fixture
def inspector():
    class Inspector:
        calls = 0

        def inspect(self, source):
            self.calls += 1
            return VideoMetadata(stream_index=0, codec="synthetic", width=640, height=360)
    return Inspector()
