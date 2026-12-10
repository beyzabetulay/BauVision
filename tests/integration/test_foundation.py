"""FR-PRJ-003 and NFR-EXT-001: real profile loading without an application stack."""

from pathlib import Path
import subprocess
import sys

import pytest

from baufortschritt.core.config import load_camera_profile

pytestmark = pytest.mark.integration


def test_documented_example_loads_without_modifying_input(repository_root: Path) -> None:
    path = repository_root / "configs/profiles/synthetic-camera.toml"
    before = path.read_bytes()
    profile = load_camera_profile(path)
    assert profile.project_id == "synthetic-project"
    assert profile.camera_id == "synthetic-camera"
    assert profile.daily_reference_hour == 12
    profile.validate_for_image(260, 60)
    assert path.read_bytes() == before


def test_import_and_profile_loading_without_optional_stack(
    repository_root: Path, tmp_path: Path
) -> None:
    # An isolated Python process avoids pytest plugins or preloaded packages
    # concealing a forbidden import. Missing optional libraries must not matter.
    script = '''
import importlib.abc
from pathlib import Path
import sys

class BlockOptionalStack(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname.split(".")[0] in {
            "fastapi", "sqlalchemy", "alembic", "cv2", "skimage", "numpy",
            "pytesseract", "backend", "frontend", "experiments",
        }:
            raise RuntimeError("Forbidden dependency: " + fullname)

sys.meta_path.insert(0, BlockOptionalStack())
sys.path.insert(0, sys.argv[1])
from baufortschritt.core.config import load_camera_profile
profile = load_camera_profile(Path(sys.argv[2]))
assert profile.camera_id == "synthetic-camera"
'''
    result = subprocess.run(
        [
            sys.executable, "-I", "-B", "-c", script,
            str(repository_root / "src"),
            str(repository_root / "configs/profiles/synthetic-camera.toml"),
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    assert result.returncode == 0, result.stderr
