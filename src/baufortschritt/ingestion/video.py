"""FR-VID-002/003/004: streaming consumption with source integrity and accounting."""

from collections.abc import Callable
from contextlib import closing, contextmanager, ExitStack
import os
import time

from baufortschritt.ingestion.decoder import DecodeLimits, PyAvDecoder, SequentialDecoder
from baufortschritt.ingestion.errors import ErrorCode, InventoryError
from baufortschritt.ingestion.fingerprint import fingerprint_file, identity_from_stat, observe_identity, resolve_source
from baufortschritt.ingestion.frames import DecodedFrame, FrameData, FrameProvenance
from baufortschritt.ingestion.models import AuthorizedLocalSource, SourceRegistration, SourceType
from baufortschritt.ingestion.progress import (
    CancellationToken, IngestionProgress, IngestionResult, ProcessingState, VideoWarning,
)


class VideoIngestor:
    def __init__(self, decoder: SequentialDecoder | None = None, limits: DecodeLimits | None = None):
        self.decoder = decoder if decoder is not None else PyAvDecoder()
        self.limits = limits or DecodeLimits()

    def run(
        self, source: AuthorizedLocalSource, registration: SourceRegistration,
        consume: Callable[[DecodedFrame], None], *, cancellation: CancellationToken | None = None,
        on_progress: Callable[[IngestionProgress], None] | None = None,
    ) -> IngestionResult:
        """Synchronous callback/backpressure; consumers must manage partial side effects."""
        token = cancellation if cancellation is not None else CancellationToken()
        started = time.monotonic()
        state = ProcessingState.RUNNING
        decoded = delivered = warning_count = 0
        position = origin = previous = None
        total = registration.metadata.declared_frame_count if registration.metadata else None
        warnings: set[VideoWarning] = set()
        info = error = None
        matched = False
        decoding_seconds = consumer_seconds = 0.0

        @contextmanager
        def decoding_time():
            nonlocal decoding_seconds
            tick = time.monotonic()
            try:
                yield
            finally:
                decoding_seconds += time.monotonic() - tick

        def check() -> None:
            if token.is_cancelled():
                raise InventoryError(ErrorCode.CANCELLED)
            if (self.limits.max_elapsed_seconds is not None and time.monotonic() - started > self.limits.max_elapsed_seconds) or decoding_seconds > self.limits.max_decode_seconds:
                raise InventoryError(ErrorCode.RESOURCE_LIMIT)

        def hash_cancelled() -> bool:
            check()
            return False

        def snapshot() -> IngestionProgress:
            return IngestionProgress(state, decoded, delivered, position, total,
                                     time.monotonic() - started, warning_count, int(error is not None),
                                     decoding_seconds, consumer_seconds)

        def notify() -> None:
            if on_progress is not None:
                try:
                    on_progress(snapshot())
                except Exception:
                    raise InventoryError(ErrorCode.PROGRESS_FAILED) from None

        def warn(code: VideoWarning) -> None:
            nonlocal warning_count
            warnings.add(code)
            warning_count += 1

        try:
            check()
            notify()
            if registration.source_type != SourceType.VIDEO or registration.metadata is None:
                raise InventoryError(ErrorCode.UNSUPPORTED_TYPE)
            before = fingerprint_file(source, cancelled=hash_cancelled)
            if before != registration.file:
                raise InventoryError(ErrorCode.SOURCE_MISMATCH)
            path = resolve_source(source)
            flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
            descriptor = os.open(path, flags)
            with os.fdopen(descriptor, "rb") as file:
                if identity_from_stat(os.fstat(file.fileno())) != before.identity:
                    raise InventoryError(ErrorCode.SOURCE_CHANGED)
                with ExitStack() as stack:
                    with decoding_time():
                        session = stack.enter_context(self.decoder.open(file, registration.metadata.stream_index, self.limits))
                    info = session.info
                    if session.stream_index != registration.metadata.stream_index:
                        raise InventoryError(ErrorCode.STREAM_MISMATCH)
                    native_total = session.declared_frame_count
                    if native_total is not None:
                        if type(native_total) is not int or native_total < 0 or (total is not None and total != native_total):
                            raise InventoryError(ErrorCode.INVALID_METADATA)
                        total = native_total
                    iterator = session.frames()
                    with closing(iterator):
                        while True:
                            check()
                            if observe_identity(source) != before.identity:
                                raise InventoryError(ErrorCode.SOURCE_CHANGED)
                            try:
                                with decoding_time():
                                    image = next(iterator)
                            except StopIteration:
                                break
                            check()
                            if not isinstance(image, FrameData):
                                raise InventoryError(ErrorCode.DECODE_FAILED)
                            decoded += 1
                            if len(image.pixels) > self.limits.max_frame_bytes:
                                raise InventoryError(ErrorCode.RESOURCE_LIMIT)
                            instant = image.presentation_seconds
                            if decoded == 1:
                                origin = instant
                            position = None if instant is None or origin is None else instant - origin
                            if instant is None:
                                warn(VideoWarning.MISSING_TIMING)
                            elif previous is not None and instant < previous:
                                warn(VideoWarning.NONMONOTONIC_PTS)
                            if instant is not None:
                                previous = instant
                            if total is not None and decoded > total:
                                raise InventoryError(ErrorCode.CORRUPT_MEDIA)
                            frame = DecodedFrame(FrameProvenance.from_registration(registration, decoded), image, position)
                            consumer_started = time.monotonic()
                            try:
                                consume(frame)
                            except InventoryError as failure:
                                if failure.code == ErrorCode.CANCELLED:
                                    raise
                                raise InventoryError(ErrorCode.CONSUMER_FAILED) from None
                            except Exception:
                                raise InventoryError(ErrorCode.CONSUMER_FAILED) from None
                            finally:
                                consumer_seconds += time.monotonic() - consumer_started
                            delivered += 1
                            check()
                            if observe_identity(source) != before.identity or identity_from_stat(os.fstat(file.fileno())) != before.identity:
                                raise InventoryError(ErrorCode.SOURCE_CHANGED)
                            notify()
                check()
                if identity_from_stat(os.fstat(file.fileno())) != before.identity:
                    raise InventoryError(ErrorCode.SOURCE_CHANGED)
            # Exactly one preflight and one completion hash; no per-frame hashing.
            if fingerprint_file(source, cancelled=hash_cancelled) != before:
                raise InventoryError(ErrorCode.SOURCE_CHANGED)
            check()
            if decoded == 0 or (total is not None and total != decoded):
                raise InventoryError(ErrorCode.CORRUPT_MEDIA)
            matched = total is not None
            if total is None:
                warn(VideoWarning.UNVERIFIED_COVERAGE)
            state = ProcessingState.COMPLETED
        except InventoryError as failure:
            if failure.code == ErrorCode.CANCELLED:
                state = ProcessingState.CANCELLED
            else:
                state, error = ProcessingState.FAILED, failure.code
        except OSError:
            state, error = ProcessingState.FAILED, ErrorCode.UNREADABLE
        except Exception:
            state, error = ProcessingState.FAILED, ErrorCode.DECODE_FAILED
        try:
            notify()
        except InventoryError:
            state, error, matched = ProcessingState.FAILED, ErrorCode.PROGRESS_FAILED, False
        return IngestionResult(snapshot(), tuple(sorted(warnings)), error, info,
                               matched and state == ProcessingState.COMPLETED)
