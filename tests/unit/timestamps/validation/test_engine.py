"""FR-VAL-001–003/005: candidate plausibility is separate from truth."""
from dataclasses import replace
from datetime import date
import pytest
from baufortschritt.core.config import ConfigurationError
from baufortschritt.timestamps.validation.contracts import DecisionStatus as S, Reason as R, CivilHour, ExpectedSource
from baufortschritt.timestamps.validation.engine import TimestampValidator
from baufortschritt.timestamps.validation.policy import ValidationPolicy


def provisional():
    return ValidationPolicy(acceptance='provisional_consistency',expected_start=date(2026,1,1),expected_end=date(2026,12,31))


def test_default_reviews_and_explicit_provisional_policy(validation_fixture):
    _,_,_,evidence,validator=validation_fixture
    original=evidence()
    decision=validator().validate(original)
    assert decision.status==S.REVIEW_REQUIRED and decision.selected is None
    assert decision.proposed==CivilHour(date(2026,5,8),12)
    accepted=validator(provisional()).validate(original)
    assert accepted.status==S.VALIDATED and accepted.selected==decision.proposed
    assert R.PROVISIONAL in accepted.reasons
    assert accepted.evidence is original and len(accepted.evidence_sha256)==64
    assert accepted.frame==original.provenance and accepted.profile==original.profile
    assert accepted.history[0].origin=='automatic' and accepted.history[0].reviewer is None
    assert all(not c.verified for f in original.fields for c in f.candidates)


@pytest.mark.parametrize('day,weekday,state', [('2026-02-29','SUN',S.REVIEW_REQUIRED),('2026-04-31','FRI',S.REVIEW_REQUIRED),
    ('2028-02-29','TUE',S.REJECTED),('2026-05-08','MON',S.REJECTED),('2026-01-01','THU',S.VALIDATED),('2026-12-31','THU',S.VALIDATED)])
def test_calendar_range_weekday(validation_fixture,day,weekday,state):
    _,_,backend,evidence,validator=validation_fixture
    backend.values.update({'date-gray':day,'date-clahe':day,'weekday-0':weekday,'weekday-1':weekday})
    assert validator(provisional()).validate(evidence()).status==state


@pytest.mark.parametrize('hour,state', [('00',S.VALIDATED),('23',S.VALIDATED),('24',S.REVIEW_REQUIRED),('7',S.REVIEW_REQUIRED)])
def test_hour_bounds(validation_fixture,hour,state):
    _,_,backend,evidence,validator=validation_fixture
    backend.values.update({'hour-psm8':hour,'hour-psm13':hour})
    assert validator(provisional()).validate(evidence()).status==state


def test_correlated_wrong_agreement_has_no_independent_hour_confirmation(validation_fixture):
    _,_,backend,evidence,validator=validation_fixture
    backend.values.update({'hour-psm8':'22','hour-psm13':'22','weekday-0':'','weekday-1':''})
    decision=validator(provisional()).validate(evidence())
    assert decision.status==S.REVIEW_REQUIRED and decision.selected is None
    assert R.WEEKDAY_MISSING in decision.reasons
    # An explicit experimental policy CAN still accept a valid wrong hour with
    # matching independently OCR'd weekday. Document the limitation, never hide it.
    backend.values.update({'weekday-0':'FRI','weekday-1':'FRI'})
    experimental=validator(provisional()).validate(evidence())
    assert experimental.status==S.VALIDATED and experimental.selected.hour==22


def test_conflicts_are_retained_even_when_one_candidate_fails(validation_fixture):
    _,_,backend,evidence,validator=validation_fixture
    backend.values['date-clahe']='2025-05-08'
    decision=validator(provisional()).validate(evidence())
    assert decision.status==S.REVIEW_REQUIRED and decision.proposed is None
    assert len(decision.assessments)==2 and sum(a.valid for a in decision.assessments)==1
    assert R.CONFLICT in decision.ambiguity


def test_missing_fields_and_candidate_limit(validation_fixture):
    _,_,backend,evidence,validator=validation_fixture
    blank=replace(evidence(),fields=())
    assert validator().validate(blank).status==S.UNRECOGNIZED
    assert validator().validate(replace(evidence(),fields=evidence().fields[:1])).status==S.REVIEW_REQUIRED
    backend.values['hour-psm13']='17'
    result=validator(ValidationPolicy(max_candidates=1)).validate(evidence())
    assert R.CANDIDATE_LIMIT in result.reasons and not result.assessments
    assert len(result.evidence.fields[1].candidates)==2


@pytest.mark.parametrize('mismatch', ['profile','source','fingerprint','stream','project','camera','recipe'])
def test_identity_and_recipe_mismatches(validation_fixture,mismatch):
    _,_,_,evidence,validator=validation_fixture
    item=evidence()
    if mismatch=='profile': item=replace(item,profile=replace(item.profile,sha256='b'*64))
    if mismatch in {'source','fingerprint','stream'}:
        changes={'source':dict(source_id='other'),'fingerprint':dict(content=replace(item.provenance.content,sha256='b'*64)), 'stream':dict(stream_index=2)}[mismatch]
        item=replace(item,provenance=replace(item.provenance,**changes))
    if mismatch in {'project','camera'}:
        changes={mismatch+'_id':'other'}
        item=replace(item,provenance=replace(item.provenance,**changes),profile=replace(item.profile,**changes))
    if mismatch=='recipe':
        field=item.fields[0]
        attempt=replace(field.attempts[0],strategy=replace(field.attempts[0].strategy,psm=8))
        item=replace(item,fields=(replace(field,attempts=(attempt,)+field.attempts[1:]),)+item.fields[1:])
    assert validator().validate(item).status==S.REJECTED


def test_cadence_and_unsupported_configuration(validation_fixture):
    profile,frame,_,evidence,_=validation_fixture
    for interval in [300,420]:
        with pytest.raises(ConfigurationError): TimestampValidator(replace(profile,capture_interval_minutes=interval),ValidationPolicy(),ExpectedSource(frame.provenance))
    validator=TimestampValidator(replace(profile,capture_interval_minutes=120),ValidationPolicy(cadence_anchor_hour=1),ExpectedSource(frame.provenance))
    assessment=validator.assess(CivilHour(date(2026,5,8),12))
    assert not assessment.valid and R.OFF_CADENCE in [c.reason for c in assessment.checks]


@pytest.mark.parametrize('day,hour,resolution,count', [(date(2026,3,29),2,'nonexistent',0),
    (date(2026,10,25),2,'ambiguous',2),(date(2026,3,29),3,'unique',1),(date(2026,10,25),3,'unique',1)])
def test_berlin_dst(validation_fixture,day,hour,resolution,count):
    *_,validator=validation_fixture
    item=validator().assess(CivilHour(day,hour))
    assert item.slot.resolution==resolution and len(item.slot.occurrences)==count
    assert (item.slot.resolved_key is not None)==(count==1)
    if count==2:
        assert {o.utc_offset_seconds for o in item.slot.occurrences}=={3600,7200}
        assert {o.fold for o in item.slot.occurrences}=={0,1}
        assert {o.utc_hour for o in item.slot.occurrences}=={0,1}
    if not count: assert not item.valid


def test_non_hour_utc_mapping_fails_explicitly(validation_fixture):
    profile,frame,_,_,_=validation_fixture
    validator=TimestampValidator(replace(profile,timezone='Asia/Kathmandu'),ValidationPolicy(),ExpectedSource(frame.provenance))
    item=validator.assess(CivilHour(date(2026,5,8),12))
    assert item.slot.resolution=='unsupported' and not item.valid
    assert R.ZONE_TRANSITION in [c.reason for c in item.checks]


def test_leap_year_and_optional_weekday_do_not_require_ocr_weekday(validation_fixture):
    profile,frame,backend,evidence,_=validation_fixture
    backend.values.update({'date-gray':'2028-02-29','date-clahe':'2028-02-29','weekday-0':'TUE','weekday-1':'TUE'})
    policy=ValidationPolicy(acceptance='provisional_consistency',expected_start=date(2028,1,1),expected_end=date(2028,12,31))
    result=TimestampValidator(profile,policy,ExpectedSource(frame.provenance)).validate(evidence())
    assert result.status==S.VALIDATED
    from baufortschritt.timestamps.recognition import TimestampRecognizer
    no_weekday=replace(profile,weekday_region=None,recognition=replace(profile.recognition,fields=profile.recognition.fields[:2]))
    item=TimestampRecognizer(backend).recognize(frame,no_weekday)
    result=TimestampValidator(no_weekday,ValidationPolicy(),ExpectedSource(frame.provenance)).validate(item)
    assert result.status==S.REVIEW_REQUIRED and R.WEEKDAY_MISSING in result.reasons


def test_dst_cannot_be_automatically_resolved(validation_fixture):
    _,_,backend,evidence,validator=validation_fixture
    for day,reason,status in [('2026-03-29',R.DST_NONEXISTENT,S.REJECTED),('2026-10-25',R.DST_AMBIGUOUS,S.REVIEW_REQUIRED)]:
        backend.values.update({'date-gray':day,'date-clahe':day,'hour-psm8':'02','hour-psm13':'02','weekday-0':'SUN','weekday-1':'SUN'})
        result=validator(provisional()).validate(evidence())
        assert result.status==status and result.selected is None and reason in result.reasons


def test_confidence_and_pts_cannot_promote_or_change_a_decision(validation_fixture):
    from decimal import Decimal
    from fractions import Fraction
    from baufortschritt.timestamps.models import OcrWord
    _,_,_,evidence,validator=validation_fixture
    original=evidence(); decisions=[]
    for score in [Decimal('0'),Decimal('100')]:
        fields=[]
        for field in original.fields:
            attempts=tuple(replace(a,response=replace(a.response,words=(OcrWord(a.response.raw_text,score,(0,0,1,1)),))) for a in field.attempts)
            fields.append(replace(field,attempts=attempts))
        item=replace(original,fields=tuple(fields),pts=999999,time_base=Fraction(1,7))
        decisions.append(validator().validate(item))
    assert decisions[0].status==decisions[1].status==S.REVIEW_REQUIRED
    assert decisions[0].assessments==decisions[1].assessments
    assert decisions[0].selected is None and decisions[0].proposed.hour==12


def test_registration_profile_binding_is_not_replaced_by_recognition_profile(validation_fixture):
    profile,frame,_,evidence,_=validation_fixture
    from baufortschritt.ingestion.models import CameraProfileReference
    wrong_reference=replace(CameraProfileReference.from_profile(profile),sha256='b'*64)
    validator=TimestampValidator(profile,ValidationPolicy(),ExpectedSource(frame.provenance,wrong_reference))
    result=validator.validate(evidence())
    assert result.status==S.REJECTED and R.PROFILE_MISMATCH in result.reasons



def test_unsupported_slot_mapping_never_exposes_resolved_storage_key(validation_fixture):
    *_,validator=validation_fixture
    slot=validator().assess(CivilHour(date(2026,5,8),12)).slot
    assert slot.resolved_key is not None
    assert replace(slot,resolution='unsupported').resolved_key is None
