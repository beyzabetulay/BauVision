"""Shared, portable identifier invariants for configuration and source domains."""

import re

_RESERVED = {"con", "prn", "aux", "nul"} | {
    f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
}


def validate_identifier(value: object) -> str:
    if not isinstance(value, str) or re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", value) is None or value in _RESERVED:
        raise ValueError("Invalid identifier")
    return value


class Identifier(str):
    def __new__(cls, value: str):
        return super().__new__(cls, validate_identifier(value))


class ProjectId(Identifier):
    """Project association, never derived from a file hash."""


class CameraId(Identifier):
    """Camera identifier scoped by its project."""


class SourceId(Identifier):
    """Registration identity, independent of content and filesystem location."""
