"""FR-VAL-004: repeats/gaps/unknowns and bounded per-source chronology."""
from dataclasses import replace
import hashlib
from baufortschritt.timestamps.evidence import evidence_json
import pytest
from baufortschritt.timestamps.validation.contracts import Reason as R
from baufortschritt.timestamps.validation.temporal import TemporalValidator


def observations(fixture,values):
    _,_,backend,evidence,validator=fixture
    for ordinal,(day,hour) in enumerate(values,1):
        backend.values.update({'date-gray':day,'date-clahe':day,'hour-psm8':hour,'hour-psm13':hour,'weekday-0':'','weekday-1':''})
        item=evidence()
        item=replace(item,provenance=replace(item.provenance,ordinal=ordinal))
        yield validator().validate(item)


def ordered(**kwargs): return TemporalValidator(ordered_sources=frozenset({'synthetic-source'}),**kwargs)


def test_repeated_frames_and_missing_intervals(validation_fixture):
    temporal=ordered()
    records=list(observations(validation_fixture,[('2026-05-08','12'),('2026-05-08','12'),('2026-05-08','15')]))
    decisions=[temporal.observe(d) for d in records]
    assert R.REPEATED in decisions[1].reasons and R.GAP in decisions[2].reasons
    assert [d.proposed.hour for d in decisions]==[12,12,15]
    assert len(decisions[2].history)==2
    assert decisions[2].history[-1].previous_sha256==records[2].sha256


@pytest.mark.parametrize('before,after', [('2026-05-08','2026-05-09'),('2026-05-31','2026-06-01'),('2026-12-31','2027-01-01')])
def test_calendar_transitions(validation_fixture,before,after):
    temporal=ordered()
    decisions=[temporal.observe(d) for d in observations(validation_fixture,[(before,'23'),(after,'00')])]
    assert R.GAP not in decisions[-1].reasons and R.NON_MONOTONIC not in decisions[-1].reasons


def test_non_monotonic_untrusted_and_unknown(validation_fixture):
    records=list(observations(validation_fixture,[('2026-05-08','12'),('2026-05-08','10'),('',''),('2026-05-08','15')]))
    temporal=ordered()
    decisions=[temporal.observe(d) for d in records]
    assert R.NON_MONOTONIC in decisions[1].reasons
    assert R.CONTEXT_UNKNOWN in decisions[2].reasons
    assert R.GAP not in decisions[3].reasons
    untrusted=TemporalValidator().observe(records[1])
    assert R.ORDER_UNTRUSTED in untrusted.reasons and R.NON_MONOTONIC not in untrusted.reasons


def test_conflicting_intermediate_breaks_continuity(validation_fixture):
    records=list(observations(validation_fixture,[('2026-05-08','12'),('2026-05-08','13'),('2026-05-08','15')]))
    conflict=replace(records[1],assessments=records[1].assessments+records[0].assessments)
    temporal=ordered()
    temporal.observe(records[0]); temporal.observe(conflict)
    assert R.GAP not in temporal.observe(records[2]).reasons


def test_non_monotonic_locator_and_multiple_sources_are_isolated(validation_fixture):
    records=list(observations(validation_fixture,[('2026-05-08','12'),('2026-05-08','10')]))
    temporal=ordered(max_sources=1)
    temporal.observe(records[0])
    bad_evidence=replace(records[1].evidence,provenance=replace(records[1].frame,ordinal=1))
    bad=replace(records[1],evidence=bad_evidence,evidence_sha256=hashlib.sha256(evidence_json(bad_evidence).encode()).hexdigest())
    assert R.ORDER_LOCATOR in temporal.observe(bad).reasons
    other_evidence=replace(records[1].evidence,provenance=replace(records[1].frame,source_id='other'))
    other=replace(records[1],evidence=other_evidence,evidence_sha256=hashlib.sha256(evidence_json(other_evidence).encode()).hexdigest())
    temporal=TemporalValidator(ordered_sources=frozenset({'synthetic-source','other'}),max_sources=1)
    temporal.observe(records[0])
    result=temporal.observe(other)
    assert R.NON_MONOTONIC not in result.reasons and R.CONTEXT_EVICTED in result.reasons
    assert temporal.context_size==1
    temporal.clear(); assert temporal.context_size==0


def test_dst_transitions_and_ambiguous_intermediate(validation_fixture):
    temporal=ordered()
    results=[temporal.observe(d) for d in observations(validation_fixture,[('2026-03-29','01'),('2026-03-29','03')])]
    assert R.GAP not in results[1].reasons  # No nonexistent 02 capture is invented.
    temporal=ordered()
    results=[temporal.observe(d) for d in observations(validation_fixture,[('2026-10-25','01'),('2026-10-25','02'),('2026-10-25','03')])]
    assert R.DST_AMBIGUOUS in results[1].reasons
    assert R.CONTEXT_UNKNOWN in results[2].reasons and R.GAP not in results[2].reasons


def test_manual_correction_drives_context_without_changing_original_ocr(validation_fixture):
    from datetime import date,datetime,timezone
    from baufortschritt.timestamps.validation.contracts import CivilHour
    from baufortschritt.timestamps.validation.review import HumanAction,apply_review
    *_,evidence,validator=validation_fixture
    original=validator().validate(evidence())
    action=HumanAction('review-one','reviewer-one',datetime(2026,12,10,tzinfo=timezone.utc),'correct','Synthetic inspection',CivilHour(date(2026,5,8),17),supporting_reference='inspection-one')
    corrected=apply_review(original,action,validator())
    temporal=ordered(); result=temporal.observe(corrected)
    assert result.selected.hour==17 and result.selected_slot.civil.hour==17
    assert result.evidence.fields[1].candidates[0].value==12
