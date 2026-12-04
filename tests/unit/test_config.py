"""FR-PRJ-003: invalid profile input must fail before media processing."""

from dataclasses import FrozenInstanceError, replace
from pathlib import Path

import pytest

from baufortschritt.core.config import ConfigurationError, TimestampRegion, load_camera_profile


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('project_id = "synthetic-project"', 'project_id = "../escape"'),
        ('camera_id = "synthetic-camera"', "camera_id = 'C:\\escape'"),
        ('camera_id = "synthetic-camera"', 'camera_id = "/absolute"'),
        ('camera_id = "synthetic-camera"', 'camera_id = ""'),
        ('schema_version = 1', 'schema_version = 2'),
        ('schema_version = 1', 'schema_version = true'),
        ('capture_interval_minutes = 60', 'capture_interval_minutes = 0'),
        ('capture_interval_minutes = 60', 'capture_interval_minutes = 1441'),
        ('capture_interval_minutes = 60', 'capture_interval_minutes = 1.5'),
        ('capture_interval_minutes = 60', 'capture_interval_minutes = true'),
        ('daily_reference_hour = 12', 'daily_reference_hour = 24'),
        ('daily_reference_hour = 12', 'daily_reference_hour = -1'),
        ('timezone = "Europe/Berlin"', 'timezone = ""'),
        ('timestamp_formats = ["%Y-%m-%d %H"]', 'timestamp_formats = []'),
        ('timestamp_formats = ["%Y-%m-%d %H"]', 'timestamp_formats = [1]'),
        ('timestamp_formats = ["%Y-%m-%d %H"]', 'timestamp_formats = [" "]'),
        ('width = 200', 'width = 0'),
        ('x = 0', 'x = -1'),
        ('height = 60', 'height = true'),
        ('[timestamp_regions.hour]', '[timestamp_regions.weekday]'),
    ],
)
def test_invalid_profiles_are_rejected(tmp_path: Path, profile_text: str, old: str, new: str) -> None:
    path = tmp_path / "invalid.toml"
    path.write_text(profile_text.replace(old, new), encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_camera_profile(path)


@pytest.mark.parametrize("mutation", ["unknown", "missing", "malformed"])
def test_schema_drift_and_malformed_toml_fail(
    tmp_path: Path, profile_text: str, mutation: str
) -> None:
    variants = {
        "unknown": 'unexpected = "value"\n' + profile_text,
        "missing": profile_text.replace('timezone = "Europe/Berlin"\n', ''),
        "malformed": 'schema_version = [',
    }
    path = tmp_path / "invalid.toml"
    path.write_text(variants[mutation], encoding="utf-8")
    with pytest.raises(ConfigurationError):
        load_camera_profile(path)


def test_error_does_not_expose_input_value(tmp_path: Path, profile_text: str) -> None:
    sentinel = "synthetic-invalid-value/with-private-looking-label"
    path = tmp_path / "invalid.toml"
    path.write_text(profile_text.replace("synthetic-project", sentinel), encoding="utf-8")
    with pytest.raises(ConfigurationError) as error:
        load_camera_profile(path)
    assert sentinel not in str(error.value)


def test_missing_profile_has_domain_error_without_path(tmp_path: Path) -> None:
    path = tmp_path / "synthetic-missing.toml"
    with pytest.raises(ConfigurationError) as error:
        load_camera_profile(path)
    assert str(path) not in str(error.value)
    assert error.value.__suppress_context__


def test_loaded_profile_is_immutable(profile_path: Path) -> None:
    profile = load_camera_profile(profile_path)
    with pytest.raises(FrozenInstanceError):
        profile.camera_id = "changed-camera"


@pytest.mark.parametrize("interval", [1, 60, 1440])
def test_valid_capture_interval_boundaries(
    tmp_path: Path, profile_text: str, interval: int
) -> None:
    path = tmp_path / "profile.toml"
    path.write_text(
        profile_text.replace("capture_interval_minutes = 60", f"capture_interval_minutes = {interval}"),
        encoding="utf-8",
    )
    assert load_camera_profile(path).capture_interval_minutes == interval


@pytest.mark.parametrize("zone", ["Unknown/Zone", "../UTC", "/UTC", "Europe//Berlin", "Europe/Berlin/", "Europe"])
def test_unknown_or_unsafe_zones_fail(profile_path: Path, zone: str) -> None:
    profile = load_camera_profile(profile_path)
    with pytest.raises(ConfigurationError):
        replace(profile, timezone=zone)


@pytest.mark.parametrize("zone", ["UTC", "Europe/Berlin", "Europe/Istanbul", "Etc/GMT+1"])
def test_iana_zones_are_portable(profile_path: Path, zone: str) -> None:
    profile = load_camera_profile(profile_path)
    assert replace(profile, timezone=zone).timezone == zone


@pytest.mark.parametrize("identifier", ["con", "prn", "aux", "nul", "com1", "lpt9"])
def test_windows_reserved_ids_fail_direct_construction(profile_path: Path, identifier: str) -> None:
    profile = load_camera_profile(profile_path)
    with pytest.raises(ConfigurationError):
        replace(profile, camera_id=identifier)


@pytest.mark.parametrize("template", ["anything", "%Y-%m-%d", "%H", "%Y-%m-%d %Q", "%Y-%m-%d %H%", "%Y-%m-%d %H %H", "%Y-%m-%d %H\n", "%c", "%Y-%m-%d %-H"])
def test_invalid_or_nonportable_formats_fail(profile_path: Path, template: str) -> None:
    profile = load_camera_profile(profile_path)
    with pytest.raises(ConfigurationError):
        replace(profile, timestamp_formats=(template,))


@pytest.mark.parametrize("template", ["%Y-%m-%d %H", "%d.%m.%Y %H:%M", "%Y/%m/%d %H:%M:%S.%f%z", "%Y-%m-%d %H %%"])
def test_supported_numeric_formats(profile_path: Path, template: str) -> None:
    assert replace(load_camera_profile(profile_path), timestamp_formats=(template,)).timestamp_formats == (template,)


def test_direct_value_construction_cannot_bypass_validation(profile_path: Path) -> None:
    with pytest.raises(ConfigurationError):
        TimestampRegion(x=True, y=0, width=1, height=1)
    profile = load_camera_profile(profile_path)
    with pytest.raises(ConfigurationError):
        replace(profile, timestamp_formats=["%Y-%m-%d %H"])
    with pytest.raises(ConfigurationError):
        replace(profile, date_region={})


def test_roi_exact_boundary_is_valid_but_overflow_is_rejected(profile_path: Path) -> None:
    profile = load_camera_profile(profile_path)
    profile.validate_for_image(260, 60)
    for dimensions in [(259, 60), (260, 59), (0, 60), (True, 60)]:
        with pytest.raises(ConfigurationError):
            profile.validate_for_image(*dimensions)


def test_oversized_and_non_utf8_profiles_fail_before_parsing(tmp_path: Path) -> None:
    path = tmp_path / "oversized.toml"
    path.write_bytes(b"#" * (64 * 1024 + 1))
    with pytest.raises(ConfigurationError, match="size limit"):
        load_camera_profile(path)
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(ConfigurationError):
        load_camera_profile(path)
