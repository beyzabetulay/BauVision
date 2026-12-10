"""FR-VAL-006: distinct, immutable, attributable human correction history."""
from dataclasses import replace
from datetime import date, datetime, timezone
import pytest
from baufortschritt.timestamps.validation.contracts import CivilHour, DecisionStatus as S, Reason as R
from baufortschritt.timestamps.validation.review import HumanAction, ReviewRequest, apply_review


def action(**kwargs):
    args=dict(review_id='review-one',reviewer='reviewer-reference',reviewed_at_utc=datetime(2026,12,10,tzinfo=timezone.utc),
              action='correct',reason='Independently inspected synthetic overlay',candidate=CivilHour(date(2026,5,8),17),supporting_reference='inspection-one')
    args.update(kwargs)
    return HumanAction(**args)


def test_manual_correction_retains_ocr_and_history(validation_fixture):
    *_,evidence,validator=validation_fixture
    original=validator().validate(evidence())
    request=ReviewRequest(original)
    assert request.frame==original.frame and request.original_candidates==original.evidence.fields
    correction=apply_review(original,action(),validator())
    assert correction.status==S.VALIDATED and correction.selected.hour==17
    assert correction.evidence is original.evidence
    assert correction.history[:-1]==original.history
    assert correction.history[-1].correction and correction.history[-1].origin=='manual'
    assert correction.history[-1].previous_sha256==original.sha256
    assert correction.history[-1].reviewer=='reviewer-reference'
    assert correction.history[-1].manual_assessment.candidate.hour==17
    assert original.status==S.REVIEW_REQUIRED and original.selected is None
    assert {c.value for c in correction.evidence.fields[1].candidates}=={12}
    with pytest.raises(ValueError): apply_review(correction,action(),validator())


def test_approval_and_rejection_are_explicit(validation_fixture):
    *_,evidence,validator=validation_fixture
    original=validator().validate(evidence())
    with pytest.raises(ValueError): apply_review(original,action(action='approve'),validator())
    approved=apply_review(original,action(action='approve',candidate=original.proposed),validator())
    assert R.HUMAN_APPROVAL in approved.reasons and not approved.history[-1].correction
    rejected=apply_review(approved,action(action='reject',review_id='review-two',candidate=None),validator())
    assert rejected.status==S.REJECTED and rejected.selected is None and len(rejected.history)==3


def test_manual_fold_requires_explicit_evidence(validation_fixture):
    *_,evidence,validator=validation_fixture
    original=validator().validate(evidence())
    repeated=CivilHour(date(2026,10,25),2)
    with pytest.raises(ValueError): apply_review(original,action(candidate=repeated),validator())
    corrected=apply_review(original,action(candidate=repeated,fold=1),validator())
    assert corrected.history[-1].manual_assessment.slot.resolved_key[-2:]==(1,3600)
    with pytest.raises(ValueError): apply_review(original,action(candidate=CivilHour(date(2026,3,29),2)),validator())


@pytest.mark.parametrize('changes', [dict(reviewer='../private'),dict(reviewed_at_utc=datetime(2026,1,1)),
    dict(reason=''),dict(supporting_reference=None),dict(fold=True)])
def test_review_contract_rejects_missing_or_unsafe_audit(changes):
    with pytest.raises(ValueError): action(**changes)
