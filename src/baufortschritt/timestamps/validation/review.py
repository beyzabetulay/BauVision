"""FR-VAL-006: explicit human actions; no persistence or automatic reviewer identity."""

from dataclasses import dataclass, replace
from datetime import datetime, timezone

from baufortschritt.core.identifiers import validate_identifier
from baufortschritt.timestamps.validation.contracts import (
    CivilHour, DecisionRevision, DecisionStatus, Reason, ValidationDecision,
)


@dataclass(frozen=True)
class ReviewRequest:
    decision: ValidationDecision

    @property
    def reasons(self): return self.decision.reasons

    @property
    def original_candidates(self): return self.decision.evidence.fields

    @property
    def conflicting_evidence(self):
        return tuple(f for f in self.original_candidates if len(f.candidates) > 1)

    @property
    def frame(self): return self.decision.frame

    @property
    def proposed(self): return self.decision.proposed


@dataclass(frozen=True)
class HumanAction:
    review_id: str
    reviewer: str
    reviewed_at_utc: datetime
    action: str  # approve, correct, reject
    reason: str
    candidate: CivilHour | None = None
    fold: int | None = None
    supporting_reference: str | None = None

    def __post_init__(self):
        validate_identifier(self.review_id)
        validate_identifier(self.reviewer)
        if not isinstance(self.reviewed_at_utc,datetime) or self.reviewed_at_utc.utcoffset() != timezone.utc.utcoffset(None):
            raise ValueError('Explicit UTC review audit time required')
        if self.action not in {'approve','correct','reject'} or not isinstance(self.reason,str) or not 1 <= len(self.reason.strip()) <= 512:
            raise ValueError('Explicit review action and reason required')
        if (self.action == 'reject' and self.candidate is not None) or (self.action != 'reject' and not isinstance(self.candidate,CivilHour)):
            raise ValueError('Approval/correction requires an explicit candidate')
        if self.fold is not None and (type(self.fold) is not int or self.fold not in (0,1)):
            raise ValueError('Invalid explicit fold')
        if self.supporting_reference is not None:
            validate_identifier(self.supporting_reference)
        if self.action == 'correct' and self.supporting_reference is None:
            raise ValueError('Correction requires a human evidence reference')
        if self.fold is not None and self.supporting_reference is None:
            raise ValueError('Fold resolution requires an independent human evidence reference')


def apply_review(decision, action: HumanAction, validator):
    """Append a revision; original OCR and previous decisions remain immutable."""
    if (validator.source.profile is not None and validator.source.profile != decision.profile) or validator.policy.sha256 != decision.policy_sha256 or validator.reference != decision.profile or not validator.source.matches(decision.frame):
        raise ValueError('Review context does not match the original decision')
    # Rejecting identity/recipe failures cannot be used to approve the wrong source.
    if any(c.reason in {Reason.SOURCE_MISMATCH,Reason.PROFILE_MISMATCH,Reason.EVIDENCE_MISMATCH} for c in decision.checks):
        raise ValueError('Recognition identity must be resolved before human review')
    if any(h.review_id == action.review_id for h in decision.history):
        raise ValueError('Review identity already used')
    assessment = None
    if action.action != 'reject':
        if action.action == 'approve' and action.candidate not in {a.candidate for a in decision.assessments if a.valid}:
            raise ValueError('Approval must refer to an existing valid OCR candidate')
        # Human corrections are evaluated independently of OCR weekday claims.
        assessment = validator.assess(action.candidate)
        if not assessment.valid:
            raise ValueError('Human candidate violates calendar, range, cadence or timezone constraints')
        slot = assessment.slot
        if len(slot.occurrences) == 2 and action.fold is None:
            raise ValueError('Ambiguous hour needs explicit independently supported fold')
        if action.fold is not None:
            occurrences = tuple(o for o in slot.occurrences if o.fold == action.fold)
            if not occurrences:
                raise ValueError('Fold is incompatible with the supplied civil hour')
            assessment = replace(assessment,slot=replace(slot,occurrences=occurrences,resolution='unique'))
    status = DecisionStatus.REJECTED if action.action == 'reject' else DecisionStatus.VALIDATED
    reason = {'approve':Reason.HUMAN_APPROVAL,'correct':Reason.HUMAN_CORRECTION,'reject':Reason.HUMAN_REJECTION}[action.action]
    revision = DecisionRevision(status, (reason,), action.candidate, 'manual', action.reviewer,
                                action.review_id, action.reviewed_at_utc.isoformat(), decision.sha256,
                                action.reason, action.supporting_reference, assessment,
                                action.action == 'correct')
    return replace(decision,history=decision.history+(revision,))
