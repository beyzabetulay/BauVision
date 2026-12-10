"""FR-EVT-001: one small protocol; adapters own image decoding and persistence."""

from typing import Protocol
from baufortschritt.events.models import Analysis


class Detector(Protocol):
    identifier: str
    version: str
    observation_types: tuple[str, ...]
    event_types: tuple[str, ...]

    @property
    def configuration_sha256(self) -> str: ...

    def analyze(self, rgb, *, visibility_reviewed: bool = False) -> Analysis: ...
