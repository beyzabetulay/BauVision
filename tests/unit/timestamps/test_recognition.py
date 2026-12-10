"""FR-OCR-001–004: configuration, field parsing, evidence and independent strategies."""

from dataclasses import asdict,replace
from datetime import date
import hashlib,json
from fractions import Fraction
import pytest

from baufortschritt.core.config import ConfigurationError,TimestampRegion,load_camera_profile
from baufortschritt.core.ocr_config import Preprocessing,OcrStrategy,FieldStrategies,RecognitionLimits
from baufortschritt.ingestion.errors import ErrorCode,InventoryError
from baufortschritt.ingestion.models import CameraProfileReference
from baufortschritt.ingestion.progress import CancellationToken,ProcessingState
from baufortschritt.timestamps.models import AttemptStatus,FieldStatus
from baufortschritt.timestamps.recognition import TimestampRecognizer,RecognitionConsumer,parse_candidate
from baufortschritt.timestamps.evidence import evidence_json


def test_schema_v1_preserves_digest_and_requires_opt_in(repository_root,ocr_frame):
    profile=load_camera_profile(repository_root/'configs/profiles/synthetic-camera.toml')
    values=asdict(profile)
    values.pop('recognition');values.pop('weekday_region')
    expected=hashlib.sha256(json.dumps(values,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode()).hexdigest()
    assert CameraProfileReference.from_profile(profile).sha256==expected
    with pytest.raises(ConfigurationError): TimestampRecognizer().recognize(ocr_frame,profile)


@pytest.mark.parametrize('changes',[{'precision':'minute'},{'date_format':'%Y-%m-%d %H'},{'date_format':'%d-%m'},
    {'mode':'unknown'},{'minimum_attempts':1},{'weekday_tokens':('MON',)*7}])
def test_invalid_recognition_settings(ocr_profile,changes):
    with pytest.raises(ConfigurationError): replace(ocr_profile.recognition,**changes)


@pytest.mark.parametrize('interval',[1,30,90])
def test_hour_precision_rejects_non_whole_hour_cadence(ocr_profile,interval):
    with pytest.raises(ConfigurationError): replace(ocr_profile,capture_interval_minutes=interval)


def test_two_hour_camera_and_profile_digest_changes(ocr_profile):
    assert replace(ocr_profile,capture_interval_minutes=120).recognition.precision=='hour'
    modified=replace(ocr_profile,recognition=replace(ocr_profile.recognition,mode='exhaustive'))
    assert CameraProfileReference.from_profile(modified).sha256!=CameraProfileReference.from_profile(ocr_profile).sha256


@pytest.mark.parametrize('text,expected',[('00',0),('23',23),('07',7),('7',None),('17',17),('24',None),('1 2',None),('O7',None),('',None),('１２',None)])
def test_hour_parser_never_pads_or_repairs(ocr_profile,text,expected):
    candidate=parse_candidate('hour',text,ocr_profile)
    assert (candidate.value if candidate else None)==expected


@pytest.mark.parametrize('text,valid',[('2026-05-08',True),('2026-02-29',False),('2028-02-29',True),('2026-5-08',False),('2026/05/08',False)])
def test_date_parsing_is_not_capture_verification(ocr_profile,text,valid):
    result=parse_candidate('date',text,ocr_profile)
    assert (result is not None)==valid
    if result: assert not result.verified and type(result.value)is date


def test_plausible_primary_does_not_stop_and_conflicts_are_retained(ocr_profile,ocr_frame,backend):
    backend.results['hour-psm8']=' 12\n'
    backend.results['hour-psm13']='17'
    result=TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile)
    assert len(backend.calls)==4
    hour=next(f for f in result.fields if f.field=='hour')
    assert hour.status==FieldStatus.CONFLICT
    assert {c.value for c in hour.candidates}=={12,17}
    assert hour.attempts[0].response.raw_text==' 12\n'
    assert hour.attempts[0].candidate.normalized_text=='12'
    assert result.provenance==ocr_frame.provenance and result.pts==0 and result.time_base is None
    assert result.profile==CameraProfileReference.from_profile(ocr_profile)
    assert (result.frame_width,result.frame_height,result.rotation_ccw_degrees)==(320,60,0)
    rotated=TimestampRecognizer(backend).recognize(replace(ocr_frame,image=replace(ocr_frame.image,rotation_ccw_degrees=90)),ocr_profile)
    assert rotated.rotation_ccw_degrees==90 and rotated.frame_width==320
    assert 'synthetic raw TSV' in evidence_json(result)


def test_correlated_valid_wrong_hour_agreement_remains_unverified(ocr_profile,ocr_frame,backend):
    # FR-OCR-003/004: deterministic counterpart to the native 12 -> 22 failure.
    backend.results.update({'hour-psm8':'22','hour-psm13':'22'})
    result=TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile)
    hour=result.fields[1]
    assert {a.strategy.psm for a in hour.attempts}=={8,13}
    assert [a.candidate.value for a in hour.attempts]==[22,22]
    assert hour.status==FieldStatus.CANDIDATES
    assert all(not c.verified for c in hour.candidates)
    assert [a.response.raw_text for a in hour.attempts]==['22','22']
    assert 'synthetic raw TSV' in evidence_json(result)


def test_configured_fallback_and_exhaustive_mode(ocr_profile,ocr_frame,backend):
    date_group,hour=ocr_profile.recognition.fields
    third=replace(hour.strategies[0],name='third')
    hour=replace(hour,strategies=hour.strategies+(third,))
    profile=replace(ocr_profile,recognition=replace(ocr_profile.recognition,fields=(date_group,hour)))
    backend.results['third']='12'
    TimestampRecognizer(backend).recognize(ocr_frame,profile)
    assert len(backend.calls)==4  # two matching candidates, no unnecessary third call
    backend.calls.clear()
    exhaustive=replace(profile,recognition=replace(profile.recognition,mode='exhaustive'))
    TimestampRecognizer(backend).recognize(ocr_frame,exhaustive)
    assert len(backend.calls)==5
    backend.calls.clear();backend.results['hour-psm8']='17'
    result=TimestampRecognizer(backend).recognize(ocr_frame,profile)
    assert len(backend.calls)==5 and result.fields[1].status==FieldStatus.CONFLICT


def test_weekday_is_independent_not_derived_from_date(ocr_profile,ocr_frame,backend):
    strategies=tuple(replace(s,name='weekday-'+str(i),whitelist='ABCDEFGHIJKLMNOPQRSTUVWXYZ') for i,s in enumerate(ocr_profile.recognition.fields[1].strategies))
    profile=replace(ocr_profile,weekday_region=TimestampRegion(0,0,80,40),recognition=replace(ocr_profile.recognition,fields=ocr_profile.recognition.fields+(FieldStrategies('weekday',strategies),)))
    backend.results.update({'weekday-0':'MON','weekday-1':'MON'})  # date is a Friday; no inferred replacement
    result=TimestampRecognizer(backend).recognize(ocr_frame,profile)
    assert result.fields[-1].candidates[0].value=='MON'
    assert not result.fields[-1].candidates[0].verified


@pytest.mark.parametrize('raw,status',[('',FieldStatus.EMPTY),('7',FieldStatus.MALFORMED),
    (InventoryError(ErrorCode.OCR_TIMEOUT),FieldStatus.ERROR)])
def test_empty_malformed_and_execution_failures_are_distinct(ocr_profile,ocr_frame,backend,raw,status):
    backend.results.update({'hour-psm8':raw,'hour-psm13':raw})
    result=TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile)
    assert result.fields[1].status==status
    assert (result.state==ProcessingState.FAILED)==(status==FieldStatus.ERROR)
    if status==FieldStatus.ERROR:
        assert result.fields[1].attempts[0].engine=='synthetic'
        assert result.fields[1].attempts[0].engine_version=='synthetic-1'


def test_cancellation_and_attempt_limit_keep_partial_evidence(ocr_profile,ocr_frame,backend):
    token=CancellationToken()
    real=backend.recognize
    def call(*args):
        response=real(*args);token.cancel();return response
    backend.recognize=call
    result=TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile,cancellation=token)
    assert result.state==ProcessingState.CANCELLED
    assert len(result.fields[0].attempts)==1 and result.fields[0].status==FieldStatus.INCOMPLETE
    token.cancel()
    assert not TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile,cancellation=token).fields


def test_streaming_consumer_reports_metrics_without_accumulating(ocr_profile,ocr_frame,backend):
    records,progress=[],[]
    consumer=RecognitionConsumer(TimestampRecognizer(backend),ocr_profile,records.append,on_progress=progress.append)
    consumer(ocr_frame);consumer(ocr_frame)
    assert len(records)==2 and consumer.progress.frames_processed==2
    assert consumer.progress.attempts==consumer.progress.parsed==8
    assert consumer.progress.execution_failures==0 and progress[-1]==consumer.progress
    assert consumer.progress.state==ProcessingState.RUNNING  # Only the outer ingestion run knows EOF.


def test_invalid_roi_and_scope_are_not_silently_repaired(ocr_profile,ocr_frame,backend):
    profile=replace(ocr_profile,hour_region=TimestampRegion(310,0,80,60))
    result=TimestampRecognizer(backend).recognize(ocr_frame,profile)
    assert result.failure==ErrorCode.OCR_INPUT and not backend.calls
    with pytest.raises(InventoryError): TimestampRecognizer(backend).recognize(ocr_frame,replace(ocr_profile,camera_id='other'))


@pytest.mark.parametrize('options',[{'block_size':2},{'kernel_size':4},{'scale':0},{'constant':float('nan')},{'clip_limit':0},{'method':'unknown'}])
def test_preprocessing_config_validation(options):
    with pytest.raises(ConfigurationError): Preprocessing(**options)


def test_loader_rejects_unknown_nested_config(repository_root,tmp_path):
    text=(repository_root/'configs/profiles/synthetic-ocr.toml').read_text()
    path=tmp_path/'profile.toml'
    for value in [text.replace('psm = 8','psm = 1'), text.replace('precision = "hour"','precision = "second"'),text.replace('scale = 4','unexpected = 4')]:
        path.write_text(value)
        with pytest.raises(ConfigurationError): load_camera_profile(path)


def test_configured_day_month_year_and_resource_limited_evidence(ocr_profile,ocr_frame,backend,monkeypatch):
    import baufortschritt.timestamps.recognition as module
    profile=replace(ocr_profile,recognition=replace(ocr_profile.recognition,date_format='%d.%m.%Y'))
    assert parse_candidate('date','08.05.2026',profile).value==date(2026,5,8)
    now=[0.0]
    monkeypatch.setattr(module.time,'monotonic',lambda:now[0])
    real=backend.recognize
    def slow(*args):
        value=real(*args);now[0]+=31.0;return value
    backend.recognize=slow
    result=TimestampRecognizer(backend).recognize(ocr_frame,ocr_profile)
    assert result.failure==ErrorCode.RESOURCE_LIMIT and result.state==ProcessingState.FAILED
    assert result.fields[0].status==FieldStatus.INCOMPLETE and len(result.fields[0].attempts)==1


def test_consumer_cancellation_propagates_after_recording_partial_result(ocr_profile,ocr_frame,backend):
    token=CancellationToken();token.cancel()
    records=[]
    consumer=RecognitionConsumer(TimestampRecognizer(backend),ocr_profile,records.append,cancellation=token)
    with pytest.raises(InventoryError) as error: consumer(ocr_frame)
    assert error.value.code==ErrorCode.CANCELLED and records[0].state==ProcessingState.CANCELLED


def test_incomplete_budget_preserves_conflicts_in_metrics(ocr_profile,ocr_frame,backend):
    date_group,hour=ocr_profile.recognition.fields
    hour=replace(hour,strategies=hour.strategies+(replace(hour.strategies[0],name='unused-third'),))
    profile=replace(ocr_profile,recognition=replace(ocr_profile.recognition,fields=(date_group,hour),mode='exhaustive',limits=replace(ocr_profile.recognition.limits,max_attempts=4)))
    backend.results['hour-psm13']='17'
    records=[]
    consumer=RecognitionConsumer(TimestampRecognizer(backend),profile,records.append)
    with pytest.raises(InventoryError): consumer(ocr_frame)
    assert records[0].failure==ErrorCode.RESOURCE_LIMIT and len(records[0].fields[1].candidates)==2
    assert records[0].fields[1].status==FieldStatus.INCOMPLETE
    assert consumer.progress.conflicting_fields==1
