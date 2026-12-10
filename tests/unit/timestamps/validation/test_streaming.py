"""FR-VAL-007: buffered EOF, cancellation, failures and exact partial counters."""
from dataclasses import replace
import pytest
from baufortschritt.ingestion.errors import InventoryError
from baufortschritt.ingestion.progress import CancellationToken, ProcessingState as P
from baufortschritt.timestamps.validation.contracts import Reason as R
from baufortschritt.timestamps.validation.streaming import ValidationConsumer, ValidationStreamError


def test_buffered_finalization_and_counters(validation_fixture):
    *_,evidence,validator=validation_fixture
    records,progress=[],[]
    consumer=ValidationConsumer(validator(),records.append,on_progress=progress.append)
    consumer(evidence()); assert not records and consumer.progress.buffered==1
    consumer(evidence()); assert len(records)==1
    result=consumer.finalize(P.COMPLETED)
    assert result.received==result.emitted==result.review_required==2
    assert result.buffered==0 and result.validated==result.rejected==result.unrecognized==0
    assert result.state==P.COMPLETED and consumer.temporal.context_size==0
    assert consumer.finalize(P.COMPLETED)==result and len(records)==2
    with pytest.raises(ValidationStreamError): consumer(evidence())


def test_cancellation_keeps_buffered_partial_evidence(validation_fixture):
    *_,evidence,validator=validation_fixture
    token=CancellationToken(); records=[]
    consumer=ValidationConsumer(validator(),records.append,cancellation=token)
    consumer(evidence()); token.cancel()
    with pytest.raises(InventoryError): consumer(evidence())
    result=consumer.finalize(P.CANCELLED)
    assert result.state==P.CANCELLED and result.received==result.emitted==1
    assert R.PARTIAL_RUN in records[0].reasons


def test_failures_preserve_accounting_and_do_not_retry_sink(validation_fixture):
    *_,evidence,validator=validation_fixture
    calls=[]
    def broken(item): calls.append(item); raise RuntimeError('private details')
    consumer=ValidationConsumer(validator(),broken)
    consumer(evidence())
    with pytest.raises(ValidationStreamError,match='decision_sink_failed'): consumer(evidence())
    result=consumer.finalize(P.FAILED)
    assert result.state==P.FAILED and result.failure=='decision_sink_failed'
    assert result.received==2 and result.buffered==result.failed_frames==1 and result.emitted==0 and len(calls)==1


def test_progress_and_invalid_evidence_fail_explicitly(validation_fixture):
    *_,evidence,validator=validation_fixture
    def broken(progress): raise RuntimeError('private callback')
    consumer=ValidationConsumer(validator(),lambda _:None,on_progress=broken)
    with pytest.raises(ValidationStreamError,match='progress_callback_failed'): consumer(evidence())
    # Final callback also fails; state stays failed and pending record was flushed.
    with pytest.raises(ValidationStreamError): consumer.finalize(P.FAILED)
    assert consumer.progress.emitted==1 and consumer.progress.state==P.FAILED
    consumer=ValidationConsumer(validator(),lambda _:None)
    with pytest.raises(ValidationStreamError,match='validation_failed'): consumer(object())
    result=consumer.finalize(P.FAILED)
    assert result.received==result.failed_frames==1 and result.emitted==0



def test_cancellation_inside_recognition_preserves_last_raw_attempt(validation_fixture):
    from baufortschritt.timestamps.recognition import RecognitionConsumer,TimestampRecognizer
    profile,frame,backend,_,validator=validation_fixture
    token=CancellationToken(); records=[]
    original=backend.recognize
    def cancel_during_call(*args):
        response=original(*args)
        token.cancel()
        return response
    backend.recognize=cancel_during_call
    validation=ValidationConsumer(validator(),records.append,cancellation=token)
    recognition=RecognitionConsumer(TimestampRecognizer(backend),profile,validation,cancellation=token)
    with pytest.raises(InventoryError): recognition(frame)
    summary=validation.finalize(P.CANCELLED)
    assert summary.received==summary.emitted==1 and summary.state==P.CANCELLED
    assert records[0].evidence.state==P.CANCELLED
    assert len(records[0].evidence.fields[0].attempts)==1
    assert records[0].evidence.fields[0].attempts[0].response.raw_tsv=='synthetic TSV'
    assert R.PARTIAL_RUN in records[0].reasons
