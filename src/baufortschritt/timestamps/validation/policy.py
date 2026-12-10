"""FR-VAL-002/003: separately versioned policy, no changes to camera hashes."""

from dataclasses import dataclass
from datetime import date
import hashlib
from pathlib import Path
import tomllib

from baufortschritt.core.config import ConfigurationError, MAX_PROFILE_BYTES
from baufortschritt.timestamps.evidence import evidence_json


@dataclass(frozen=True)
class ValidationPolicy:
    version: str = 'conservative-v1'
    acceptance: str = 'review_only'
    expected_start: date | None = None
    expected_end: date | None = None
    precision: str = 'hour'
    cadence_anchor_hour: int = 0
    max_candidates: int = 64
    context_sources: int = 16

    def __post_init__(self):
        if self.version != 'conservative-v1' or self.acceptance not in {'review_only', 'provisional_consistency'}:
            raise ConfigurationError('Unsupported validation policy')
        if self.precision != 'hour':
            raise ConfigurationError('Only hour validation precision is supported')
        if (self.expected_start is None) != (self.expected_end is None):
            raise ConfigurationError('Both expected date bounds are required')
        if self.expected_start is not None and (type(self.expected_start) is not date or type(self.expected_end) is not date or self.expected_start > self.expected_end):
            raise ConfigurationError('Invalid expected capture date range')
        if self.acceptance == 'provisional_consistency' and self.expected_start is None:
            raise ConfigurationError('Provisional acceptance requires explicit expected date bounds')
        for value, low, high in [(self.cadence_anchor_hour, 0, 23), (self.max_candidates, 1, 1024), (self.context_sources, 1, 1024)]:
            if type(value) is not int or not low <= value <= high:
                raise ConfigurationError('Invalid validation limit or cadence anchor')

    @property
    def sha256(self):
        return hashlib.sha256(evidence_json(self).encode()).hexdigest()


def load_validation_policy(path: Path) -> ValidationPolicy:
    try:
        with path.open('rb') as handle:
            payload = handle.read(MAX_PROFILE_BYTES + 1)
        if len(payload) > MAX_PROFILE_BYTES:
            raise ValueError()
        return ValidationPolicy(**tomllib.loads(payload.decode('utf-8')))
    except (OSError, ValueError, TypeError):
        raise ConfigurationError('Invalid validation policy configuration') from None
