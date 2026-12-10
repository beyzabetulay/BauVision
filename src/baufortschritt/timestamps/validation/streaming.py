"""FR-VAL-007: one buffered decision, explicit terminal accounting and cancellation."""

from dataclasses import dataclass, replace
from typing import Callable

from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.progress import CancellationToken, IngestionResult, ProcessingState
from baufortschritt.timestamps.models import FrameEvidence
from baufortschritt.timestamps.recognition import RecognitionConsumer
from baufortschritt.timestamps.validation.contracts import Check, CheckResult, DecisionStatus, ExpectedSource, Reason, ValidationDecision
from baufortschritt.timestamps.validation.engine import TimestampValidator
from baufortschritt.timestamps.validation.temporal import TemporalValidator, append_context


@dataclass(frozen=True)
class ValidationProgress:
    received: int = 0
    emitted: int = 0
    validated: int = 0
    rejected: int = 0
    unrecognized: int = 0
    review_required: int = 0
    failed_frames: int = 0
    buffered: int = 0
    state: ProcessingState = ProcessingState.RUNNING
    failure: str | None = None


class ValidationStreamError(RuntimeError):
    def __init__(self, code: str):
        self.code = code
        super().__init__('Validation stream failed: '+code)


class ValidationConsumer:
    """Evidence sink for RecognitionConsumer. Caller must finalize at outer EOF.

    Sink results are provisional until the *whole* ingestion run completes source
    integrity checks. Sink/progress exceptions produce sanitized explicit failures;
    their side effects cannot be rolled back, so a failed sink is never retried.
    """
    def __init__(self, validator: TimestampValidator, sink: Callable[[ValidationDecision], None], *,
                 ordered_sources=frozenset(), cancellation=None, on_progress=None):
        self.validator, self.sink = validator, sink
        self.token = cancellation if cancellation is not None else CancellationToken()
        self.on_progress = on_progress
        self.temporal = TemporalValidator(ordered_sources=ordered_sources,max_sources=validator.policy.context_sources,
                                          interval_hours=validator.profile.capture_interval_minutes//60)
        self.progress = ValidationProgress()
        self._pending = None
        self._terminal = False
        self._sink_failed = False

    def _notify(self):
        if self.on_progress is not None:
            try:
                self.on_progress(self.progress)
            except Exception:
                self.progress = replace(self.progress,state=ProcessingState.FAILED,failure='progress_callback_failed')
                raise ValidationStreamError('progress_callback_failed') from None

    def _emit(self):
        if self._pending is None:
            return
        item = self._pending
        try:
            self.sink(item)
        except Exception:
            self._sink_failed = True
            self.progress = replace(self.progress,state=ProcessingState.FAILED,failure='decision_sink_failed')
            raise ValidationStreamError('decision_sink_failed') from None
        self._pending = None
        counter = item.status.value
        self.progress = replace(self.progress,emitted=self.progress.emitted+1,buffered=0,
                                **{counter:getattr(self.progress,counter)+1})

    def __call__(self, evidence):
        if self._terminal or self.progress.state == ProcessingState.FAILED:
            raise ValidationStreamError('stream_not_running')
        # Recognition already produced this partial record while cancelling. Keep
        # it before RecognitionConsumer propagates cancellation to the outer run.
        partial = isinstance(evidence,FrameEvidence) and evidence.state in {ProcessingState.CANCELLED,ProcessingState.FAILED}
        if self.token.is_cancelled() and not partial:
            raise InventoryError(ErrorCode.CANCELLED)
        self.progress = replace(self.progress,received=self.progress.received+1)
        try:
            self._emit()
        except ValidationStreamError:
            self.progress = replace(self.progress,failed_frames=self.progress.failed_frames+1)
            raise
        try:
            item = self.temporal.observe(self.validator.validate(evidence))
        except Exception:
            self.progress = replace(self.progress,state=ProcessingState.FAILED,failure='validation_failed',failed_frames=self.progress.failed_frames+1)
            raise ValidationStreamError('validation_failed') from None
        self._pending = item
        self.progress = replace(self.progress,buffered=1)
        self._notify()

    def finalize(self, state: ProcessingState, *, failure: str | None = None) -> ValidationProgress:
        if self._terminal:
            return self.progress
        if not isinstance(state,ProcessingState) or state == ProcessingState.RUNNING:
            raise ValueError('Terminal outer processing state required')
        if self.progress.state == ProcessingState.FAILED:
            state, failure = ProcessingState.FAILED, self.progress.failure
        elif self.token.is_cancelled():
            state = ProcessingState.CANCELLED
        if state == ProcessingState.FAILED and failure is None:
            failure = 'outer_processing_failed'
        if self._pending is not None and state != ProcessingState.COMPLETED:
            self._pending = append_context(self._pending, (Check('processing_run',CheckResult.UNKNOWN,Reason.PARTIAL_RUN),),challenge=True)
        try:
            if not self._sink_failed:
                self._emit()
            self.progress = replace(self.progress,state=state,failure=failure)
            self._notify()
        finally:
            self._terminal = True
            self.temporal.clear()
        return self.progress


@dataclass(frozen=True)
class ValidatedRun:
    ingestion: IngestionResult
    validation: ValidationProgress


def run_validated_video(ingestor, source, registration, recognizer, profile, policy, sink, *,
                        ordered_sources=frozenset(), cancellation=None, on_progress=None) -> ValidatedRun:
    """SequentialDecoder -> recognition -> validation; no image accumulation."""
    token = cancellation if cancellation is not None else CancellationToken()
    validator = TimestampValidator(profile,policy,ExpectedSource.from_registration(registration))
    consumer = ValidationConsumer(validator,sink,ordered_sources=ordered_sources,cancellation=token,on_progress=on_progress)
    recognition = RecognitionConsumer(recognizer,profile,consumer,cancellation=token)
    try:
        ingestion = ingestor.run(source,registration,recognition,cancellation=token)
    except Exception:
        consumer.finalize(ProcessingState.FAILED,failure='ingestion_failed')
        raise ValidationStreamError('ingestion_failed') from None
    summary = consumer.finalize(ingestion.progress.state,
                                failure=ingestion.error_code.value if ingestion.error_code is not None else None)
    return ValidatedRun(ingestion,summary)
