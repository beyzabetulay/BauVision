"""Synthetic-only fixtures. pytest temporary files stay inside the repository."""

from pathlib import Path

import pytest


@pytest.fixture
def repository_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def profile_text(repository_root: Path) -> str:
    return (repository_root / "configs/profiles/synthetic-camera.toml").read_text(encoding="utf-8")


@pytest.fixture
def profile_path(tmp_path: Path, profile_text: str) -> Path:
    path = tmp_path / "synthetic-camera.toml"
    path.write_text(profile_text, encoding="utf-8")
    return path
