"""Validated camera configuration with no media, OCR or application dependencies."""

from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
import re
import tomllib
from zoneinfo import ZoneInfo
from typing import TYPE_CHECKING
if TYPE_CHECKING:
    from baufortschritt.core.ocr_config import RecognitionSettings

from baufortschritt.core.identifiers import validate_identifier

MAX_PROFILE_BYTES = 64 * 1024


class ConfigurationError(ValueError):
    """A profile is invalid. Messages intentionally omit supplied field values."""


@dataclass(frozen=True)
class TimestampRegion:
    """A rectangular pixel region; image-bound checks require decoded media."""

    x: int
    y: int
    width: int
    height: int

    def __post_init__(self) -> None:
        _integer(self.x, "region.x", 0, 100_000)
        _integer(self.y, "region.y", 0, 100_000)
        _integer(self.width, "region.width", 1, 100_000)
        _integer(self.height, "region.height", 1, 100_000)


@dataclass(frozen=True)
class CameraProfile:
    """Parsed foundation profile, independent of persistence or web frameworks.

    Both direct construction and TOML loading enforce the same invariants.
    """

    schema_version: int
    project_id: str
    camera_id: str
    timezone: str
    capture_interval_minutes: int
    daily_reference_hour: int
    timestamp_formats: tuple[str, ...]
    date_region: TimestampRegion
    hour_region: TimestampRegion
    weekday_region: TimestampRegion | None = None
    recognition: "RecognitionSettings | None" = None

    def __post_init__(self) -> None:
        _integer(self.schema_version, "schema_version", 1, 2)
        _identifier(self.project_id, "project_id")
        _identifier(self.camera_id, "camera_id")
        _validate_timezone(self.timezone)
        _validate_formats(self.timestamp_formats)
        _integer(self.capture_interval_minutes, "capture_interval_minutes", 1, 1440)
        _integer(self.daily_reference_hour, "daily_reference_hour", 0, 23)
        if not isinstance(self.date_region, TimestampRegion) or not isinstance(self.hour_region, TimestampRegion):
            raise ConfigurationError("Invalid timestamp region type")
        from baufortschritt.core.ocr_config import RecognitionSettings
        if self.schema_version == 1:
            if self.recognition is not None or self.weekday_region is not None:
                raise ConfigurationError("Recognition requires camera schema version 2")
        elif not isinstance(self.recognition, RecognitionSettings):
            raise ConfigurationError("Schema version 2 requires recognition settings")
        else:
            if self.capture_interval_minutes % 60:
                raise ConfigurationError("Hour precision requires whole-hour capture intervals")
            if self.weekday_region is not None and not isinstance(self.weekday_region, TimestampRegion):
                raise ConfigurationError("Invalid weekday region")
            if ('weekday' in {field.field for field in self.recognition.fields}) != (self.weekday_region is not None):
                raise ConfigurationError("Weekday region and strategies must be configured together")

    def validate_for_image(self, width: int, height: int) -> None:
        """Check known dimensions without decoding or modifying any image."""
        _integer(width, "image.width", 1, 100_000)
        _integer(height, "image.height", 1, 100_000)
        for region in (self.date_region, self.hour_region, self.weekday_region):
            if region is None:
                continue
            if region.x + region.width > width or region.y + region.height > height:
                raise ConfigurationError("Timestamp region exceeds image bounds")


def _integer(value: object, field: str, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ConfigurationError(f"Invalid integer field: {field}")
    return value


def _identifier(value: object, field: str) -> str:
    try:
        return validate_identifier(value)
    except ValueError:
        raise ConfigurationError(f"Invalid identifier field: {field}") from None


def _validate_timezone(value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) > 128
        or re.fullmatch(r"[A-Za-z0-9_+-]+(?:/[A-Za-z0-9_+-]+)*", value) is None
    ):
        raise ConfigurationError("Invalid timezone field")
    try:
        # Use the declared portable database, never host-local time or TZPATH.
        resource = files("tzdata.zoneinfo").joinpath(*value.split("/"))
        with resource.open("rb") as stream:
            ZoneInfo.from_file(stream, key=value)
    except (OSError, ValueError, ModuleNotFoundError):
        raise ConfigurationError("Unknown timezone or unavailable timezone database") from None


def _validate_formats(value: object) -> None:
    if not isinstance(value, tuple) or not value:
        raise ConfigurationError("Invalid timestamp_formats field")
    for template in value:
        if (
            not isinstance(template, str) or not 1 <= len(template) <= 128
            or any(ord(character) < 32 or ord(character) == 127 for character in template)
        ):
            raise ConfigurationError("Invalid timestamp format")
        directives: list[str] = []
        index = 0
        while index < len(template):
            if template[index] != "%":
                index += 1
                continue
            index += 1
            if index == len(template) or template[index] not in "YmdHMSfz%":
                raise ConfigurationError("Unsupported timestamp format directive")
            directive = template[index]
            if directive != "%":
                if directive in directives:
                    raise ConfigurationError("Repeated timestamp format directive")
                directives.append(directive)
            index += 1
        if not set("YmdH").issubset(directives):
            raise ConfigurationError("Timestamp format requires year, month, day and hour")


def _region(value: object, field: str) -> TimestampRegion:
    if not isinstance(value, dict) or set(value) != {"x", "y", "width", "height"}:
        raise ConfigurationError(f"Invalid region fields: {field}")
    return TimestampRegion(
        x=_integer(value["x"], f"{field}.x", 0, 100_000),
        y=_integer(value["y"], f"{field}.y", 0, 100_000),
        width=_integer(value["width"], f"{field}.width", 1, 100_000),
        height=_integer(value["height"], f"{field}.height", 1, 100_000),
    )


def load_camera_profile(path: Path) -> CameraProfile:
    """Read an explicitly selected TOML file and reject unknown or invalid fields.

    Callers must select an authorized configuration path. This function does not
    discover files, read environment variables, or infer missing settings.
    """
    try:
        with path.open("rb") as stream:
            payload = stream.read(MAX_PROFILE_BYTES + 1)
        if len(payload) > MAX_PROFILE_BYTES:
            raise ConfigurationError("Camera profile exceeds size limit")
        data = tomllib.loads(payload.decode("utf-8"))
    except ConfigurationError:
        raise
    except (OSError, ValueError):
        raise ConfigurationError("Cannot read camera profile as TOML") from None

    expected = {
        "schema_version", "project_id", "camera_id", "timezone",
        "capture_interval_minutes", "daily_reference_hour", "timestamp_formats",
        "timestamp_regions",
    }
    version = data.get("schema_version")
    if version == 2:
        expected.add("recognition")
    if set(data) != expected:
        raise ConfigurationError("Camera profile fields do not match schema")
    formats = data["timestamp_formats"]
    if not isinstance(formats, list):
        raise ConfigurationError("Invalid timestamp_formats field")
    regions = data["timestamp_regions"]
    if not isinstance(regions, dict) or not {"date", "hour"} <= set(regions) or set(regions) - ({"date", "hour", "weekday"} if version == 2 else {"date", "hour"}):
        raise ConfigurationError("Expected date and hour timestamp regions")
    from baufortschritt.core.ocr_config import load_recognition_settings
    return CameraProfile(
        schema_version=data["schema_version"],
        project_id=data["project_id"],
        camera_id=data["camera_id"],
        timezone=data["timezone"],
        capture_interval_minutes=data["capture_interval_minutes"],
        daily_reference_hour=data["daily_reference_hour"],
        timestamp_formats=tuple(formats),
        date_region=_region(regions["date"], "timestamp_regions.date"),
        hour_region=_region(regions["hour"], "timestamp_regions.hour"),
        weekday_region=_region(regions["weekday"], "timestamp_regions.weekday") if "weekday" in regions else None,
        recognition=load_recognition_settings(data["recognition"]) if version == 2 else None,
    )
