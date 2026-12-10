"""FR-VAL-001/006: immutable decisions and exact, path-free evidence references."""

from dataclasses import dataclass, field
from datetime import date
from enum import StrEnum
import hashlib

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.ingestion.frames import FrameProvenance
from baufortschritt.ingestion.models import CameraProfileReference, SourceRegistration
from baufortschritt.timestamps.evidence import evidence_json
from baufortschritt.timestamps.models import FrameEvidence


class DecisionStatus(StrEnum):
    VALIDATED = 'validated'
    REVIEW_REQUIRED = 'review_required'
    UNRECOGNIZED = 'unrecognized'
    REJECTED = 'rejected'


class Reason(StrEnum):
    POLICY_REVIEW = 'policy_requires_review'
    PROVISIONAL = 'provisional_consistency_acceptance'
    MISSING_FIELDS = 'missing_recognition_fields'
    INCOMPLETE = 'incomplete_recognition'
    CONFLICT = 'conflicting_candidates'
    INVALID_DATE = 'invalid_calendar_date'
    INVALID_HOUR = 'invalid_hour'
    DATE_RANGE = 'outside_expected_date_range'
    WEEKDAY_MISSING = 'independent_weekday_missing'
    WEEKDAY_MISMATCH = 'weekday_mismatch'
    PROFILE_MISMATCH = 'profile_mismatch'
    SOURCE_MISMATCH = 'source_mismatch'
    EVIDENCE_MISMATCH = 'evidence_recipe_mismatch'
    CANDIDATE_LIMIT = 'candidate_limit_exceeded'
    DST_AMBIGUOUS = 'ambiguous_local_hour'
    DST_NONEXISTENT = 'nonexistent_local_hour'
    ZONE_TRANSITION = 'unsupported_subhour_zone_transition'
    OFF_CADENCE = 'outside_capture_cadence'
    REPEATED = 'repeated_local_timestamp'
    GAP = 'possible_missing_capture_intervals'
    NON_MONOTONIC = 'non_monotonic_observation'
    ORDER_UNTRUSTED = 'chronology_not_established'
    ORDER_LOCATOR = 'non_monotonic_frame_locator'
    CONTEXT_UNKNOWN = 'temporal_context_unknown'
    CONTEXT_EVICTED = 'temporal_context_evicted'
    HUMAN_CORRECTION = 'human_supplied_correction'
    HUMAN_APPROVAL = 'human_approved_candidate'
    HUMAN_REJECTION = 'human_rejected_observation'
    PARTIAL_RUN = 'partial_processing_run'


class CheckResult(StrEnum):
    PASS = 'pass'
    FAIL = 'fail'
    UNKNOWN = 'unknown'


@dataclass(frozen=True)
class Check:
    name: str
    result: CheckResult
    reason: Reason | None = None
    observed_gap_hours: int | None = None
    possible_missing_intervals: int | None = None


@dataclass(frozen=True)
class CivilHour:
    """An hour label; intentionally has no minute, second, offset or instant."""
    day: date
    hour: int

    def __post_init__(self):
        if type(self.day) is not date:
            raise ValueError('Gregorian calendar date required')
        if type(self.hour) is not int or not 0 <= self.hour <= 23:
            raise ValueError('Hour must be in range 0–23')


@dataclass(frozen=True)
class SlotOccurrence:
    fold: int
    utc_offset_seconds: int
    # UTC *hour label*, never an exact camera capture instant.
    utc_day: date
    utc_hour: int


@dataclass(frozen=True)
class CaptureSlot:
    """Logical identity for future storage; payload identity is a separate concern."""
    project_id: str
    camera_id: str
    timezone: str
    civil: CivilHour
    occurrences: tuple[SlotOccurrence, ...]
    timezone_database: str
    resolution: str
    precision: str = 'hour'

    @property
    def resolved_key(self) -> tuple | None:
        if self.resolution != 'unique' or len(self.occurrences) != 1:
            return None
        item = self.occurrences[0]
        return (self.project_id, self.camera_id, self.timezone, self.civil.day.isoformat(),
                self.civil.hour, self.precision, item.fold, item.utc_offset_seconds)


@dataclass(frozen=True)
class CandidateAssessment:
    candidate: CivilHour
    checks: tuple[Check, ...]
    slot: CaptureSlot

    @property
    def valid(self) -> bool:
        return not any(c.result == CheckResult.FAIL for c in self.checks)


@dataclass(frozen=True)
class ExpectedSource:
    """Caller-authorized registration binding, never inferred from OCR text."""
    frame: FrameProvenance
    profile: CameraProfileReference | None = None

    def __post_init__(self):
        if not isinstance(self.frame, FrameProvenance):
            raise ValueError('Validated source binding required')
        if self.profile is not None and (not isinstance(self.profile,CameraProfileReference) or (self.frame.project_id,self.frame.camera_id) != (self.profile.project_id,self.profile.camera_id)):
            raise ValueError('Invalid registered source profile binding')

    @classmethod
    def from_registration(cls, source: SourceRegistration):
        return cls(FrameProvenance.from_registration(source, 1),source.profile)

    def matches(self, frame: FrameProvenance) -> bool:
        return (frame.source_id, frame.content, frame.project_id, frame.camera_id, frame.stream_index) == (
            self.frame.source_id, self.frame.content, self.frame.project_id, self.frame.camera_id, self.frame.stream_index)


@dataclass(frozen=True)
class DecisionRevision:
    status: DecisionStatus
    reasons: tuple[Reason, ...]
    selected: CivilHour | None
    origin: str  # automatic or manual
    reviewer: str | None = None
    review_id: str | None = None
    # User-supplied UTC audit time belongs to review history, never capture time.
    reviewed_at_utc: str | None = None
    previous_sha256: str | None = None
    review_note: str | None = None
    supporting_reference: str | None = None
    manual_assessment: CandidateAssessment | None = None
    correction: bool = False

    def __post_init__(self):
        if not isinstance(self.status, DecisionStatus) or self.origin not in {'automatic','manual'}:
            raise ValueError('Invalid decision revision')
        if not isinstance(self.reasons,tuple) or any(not isinstance(r,Reason) for r in self.reasons):
            raise ValueError('Typed decision reason codes required')
        if (self.status == DecisionStatus.VALIDATED) != isinstance(self.selected,CivilHour):
            raise ValueError('Only validated decisions select a civil hour')
        if self.selected is not None and not isinstance(self.selected,CivilHour):
            raise ValueError('Invalid selected civil hour')
        if self.origin == 'manual':
            validate_identifier(self.reviewer)
            validate_identifier(self.review_id)
            if self.reviewed_at_utc is None or self.review_note is None:
                raise ValueError('Manual revision requires explicit audit information')
        elif any(v is not None for v in (self.reviewer,self.review_id,self.reviewed_at_utc,self.review_note,self.supporting_reference,self.manual_assessment)) or self.correction:
            raise ValueError('Automatic revisions cannot claim human provenance')


@dataclass(frozen=True)
class ValidationDecision:
    evidence: FrameEvidence = field(repr=False)
    evidence_sha256: str
    policy_version: str
    policy_sha256: str
    assessments: tuple[CandidateAssessment, ...]
    checks: tuple[Check, ...]
    history: tuple[DecisionRevision, ...]
    proposed: CivilHour | None
    ambiguity: tuple[Reason, ...]

    def __post_init__(self):
        if not isinstance(self.evidence, FrameEvidence) or not isinstance(self.history,tuple) or not self.history or any(not isinstance(h,DecisionRevision) for h in self.history):
            raise ValueError('Original evidence and immutable decision history required')
        if self.evidence_sha256 != hashlib.sha256(evidence_json(self.evidence).encode()).hexdigest():
            raise ValueError('Original evidence digest mismatch')

    @property
    def selected_slot(self) -> CaptureSlot | None:
        if self.selected is None:
            return None
        for revision in reversed(self.history):
            if revision.manual_assessment is not None and revision.selected == self.selected:
                return revision.manual_assessment.slot
        return next((a.slot for a in self.assessments if a.candidate == self.selected), None)

    @property
    def frame(self) -> FrameProvenance:
        return self.evidence.provenance

    @property
    def profile(self) -> CameraProfileReference:
        return self.evidence.profile

    @property
    def status(self) -> DecisionStatus:
        return self.history[-1].status

    @property
    def selected(self) -> CivilHour | None:
        return self.history[-1].selected

    @property
    def reasons(self) -> tuple[Reason, ...]:
        return self.history[-1].reasons

    @property
    def sha256(self) -> str:
        return hashlib.sha256(evidence_json(self).encode()).hexdigest()
