# Sequential video ingestion

Implemented on `feat/video-ingestion`, based on updated main `06fb305` after the
authorized source-inventory fast-forward. Scope: sequential local video decoding,
frame provenance, integrity, progress, cancellation and optional diagnostic exports.
No OCR, camera timestamps, sampling, image deduplication, permanent dataset, API,
database or frontend source-management feature is implemented.

## Modules and interface

| Module | Responsibility |
| --- | --- |
| `frames.py` | Immutable decoder-independent FrameData, FrameProvenance and DecodedFrame |
| `decoder.py` | SequentialDecoder/VideoSession protocols, DecodeLimits and optional PyAV adapter |
| `video.py` | VideoIngestor: synchronous consumption, integrity, accounting and terminal results |
| `progress.py` | CancellationToken, progress/result values, warnings and decoder versions |
| `diagnostic.py` | Explicit selected-frame PNG consumer with path-free provenance JSONL |
| `streams.py` | One selection policy reused by ffprobe inspection and PyAV decoding |

The engine imports no application, ORM, OCR or CV package. PyAV is lazy and optional;
the `video` extra declares `av==16.0.1`. The [decoder ADR](../decisions/ADR-008-sequential-video-decoding.md)
explains its selection over CLI pairing and OpenCV position properties.

```python
from baufortschritt.ingestion import CancellationToken, VideoIngestor

token = CancellationToken()
result = VideoIngestor().run(
    authorized_source, registration, consume_frame,
    cancellation=token, on_progress=report_progress,
)
```

The caller supplies a validated video SourceRegistration and an explicitly authorized
local reference. `consume_frame(DecodedFrame)` runs synchronously once per delivered
frame, providing backpressure. A future OCR/CV consumer only needs the frame contract,
not PyAV. An alternative decoder implements `open(file, stream_index, limits)` as a
context manager yielding a VideoSession with a closeable frame generator. No scheduler,
thread pool, external service, persistent job store or event bus is required.

## Frame and presentation contract

FrameProvenance retains SourceId, SHA-256/size content fingerprint, project/camera,
selected stream index and **one-based** decoded-frame ordinal. Ordinals count frames
emitted by the decoder in presentation order, not packets, coded order, capture
events or file byte offsets. Delayed B frames are flushed. Repeated images remain
separate frames with separate ordinals; no nominal-FPS sampling or CFR conversion.

FrameData owns immutable packed RGB24 bytes, RGB channel order, top-to-bottom rows,
exact width/height and no native alignment padding. `pixels` is excluded from repr.
The bytes remain valid after advancing/closing the decoder; consumers can retain
them without copying, but own their memory budget if they accumulate results.
Original coded dimensions are preserved, including changes between frames.
Conversion to RGB uses libswscale defaults; this is not illumination normalization
or a validated colorimetric measurement pipeline.

PTS is the decoder AVFrame presentation timestamp, not packet DTS or raw camera
timestamp. Optional positive Fraction time_base and integer PTS remain independent;
known zero and negative PTS are retained. `presentation_seconds = pts * time_base`
uses exact rational arithmetic when both exist. Missing values are never filled
from FPS, mtime, neighboring records or the clock. PyAV/native decoder-provided
timestamps are preserved as media evidence, not claimed raw packet provenance.

`video_relative_seconds` subtracts the **first emitted frame's known presentation
time**. If that first frame lacks timing, the relative origin remains unknown for
the entire run; subsequent known PTS is still preserved. Individual missing timing
and regressing PTS emit warnings, never frame deletion, sorting or interpolation.
This relative origin need not equal a container's declared start time.
Camera capture timestamps remain unknown until independently recognized/trusted.

Pixels remain in coded orientation: no autorotation, cropping or rescaling. A
counterclockwise rotation hint and full nine signed-int32 display-matrix values,
when supplied on the decoded frame, are preserved. Reflection/non-right-angle
transforms are not applied. The matrix retains FFmpeg's fixed-point representation;
UI/CV orientation handling must be an explicit later transformation with provenance.

## Stream consistency and local I/O

Both inventory and decoding ignore attached pictures, prefer a default real video
stream, then the lowest numeric index. The decoder independently checks this policy
against registration; a mismatch fails before delivering frames. No assumption is
made about resolution, codec, cadence or timestamp format.

PyAV receives a read-only already-open descriptor through an opaque file-like wrapper;
the private filename never enters native diagnostics. Input read requests are bounded
by max(32 KiB, configured packet-byte limit). File protocol and self-contained demuxers
are allowlisted; custom nested I/O is rejected. No URL/playlist/image-sequence input
is enabled. Native logging stays at PyAV's default disabled level; this module does
not mutate global logging. Callers must not enable verbose native payload logging for
confidential inputs. No arbitrary-path backend or frontend endpoint is introduced.

## Integrity and lifecycle

Before decoding, one bounded SHA-256 pass must match the registration's fingerprint
and full observed file identity. Replacement/modification since registration fails.
The open descriptor is checked too. Per-frame stat checks compare path/descriptor
observations; a second hash at normal EOF detects persistent same-size changes.
There is no full-file hash per frame. Hashing checks cancellation/time limits between
chunks; cancellation/failure does not claim successful final integrity verification.
Original payloads are never written, copied or overwritten by ingestion.

This is not a filesystem snapshot or a writer lock. Hostile edit/restore races,
parent-directory replacement and later changes still require controlled immutable
roots/approved job isolation. Data can have been delivered before a late integrity
failure; consumers must keep results provisional until the terminal result is accepted.

Context managers close the frame generator, native container and input descriptor
on EOF, decode failure, cancellation and consumer exceptions. There is no decoder
subprocess to orphan. A consumer's ordinary Exception is sanitized to consumer_failed;
KeyboardInterrupt/SystemExit propagate after cleanup, never as successful results.

## Limits, progress and terminal outcomes

Default DecodeLimits: RGB payload 96 MiB/frame, compressed packet 64 MiB, elapsed
300 seconds of cumulative decoder opening/frame iteration, excluding synchronous
consumers and hashing. Overall elapsed timeout is disabled by default; callers can
explicitly configure max_elapsed_seconds. Progress separates decoding_seconds and
consumer_seconds from overall elapsed; cleanup, hashing and progress callbacks are
included only in overall elapsed. One CPU decode thread, no GPU requirement. Limits validate positive
finite values. Advertised geometry is checked before decoding and actual geometry
before RGB conversion; packet size is checked before packet.decode. Python retains
the current frame and native per-packet/reordering buffers, not the complete video.

These are not hard native-process quotas. A decoder can allocate internal buffers
before post-decode geometry checks; a packet can yield multiple frames. Cooperative
cancellation/elapsed checks run between native calls, frames, consumer calls and hash
chunks, not inside a blocking C call or caller callback. Production hostile-media
isolation and native peak-memory/performance validation remain open IT/engineering work.

Progress includes decoded and successfully delivered counts, exact current relative
position if known, declared total frames if available, monotonic elapsed time, warning/
error counts and state. No exact count comes from duration × FPS; no artificial
percentage is emitted. Decoder/library versions are retained in IngestionResult.

- **completed:** normal selected-stream EOF, successful final integrity checks, at
  least one frame and matching declared count when provided.
- **cancelled:** cooperative token observed; counters remain partial, error_count=0,
  no completed state/final verification is asserted.
- **failed:** one sanitized error code and partial counters; never published as
  success. Includes corrupt packets/frames, native errors, empty stream, count
  disagreement, source changes, resource limits and callback failures.

A decoder-emitted frame whose consumer raises counts as decoded but not successfully
delivered. That consumer may already have side effects; no rollback is provided.
Decoded counters count normalized FrameData records received from the adapter,
including a record rejected by the orchestrator's byte limit. Native work that fails
before producing a FrameData record cannot be counted as a successful decoded image;
partial native coverage remains unknown rather than being estimated.
Retries restart from frame one; consumers need provisional/idempotent handling using
source/stream/ordinal. Progress callback failures also fail the run without leaking
exceptions. A final result is returned even if the notification callback fails.

When no declared count exists, EOF yields `unverified_decode_coverage`, an unknown
total and `declared_count_matched=False`. This explicitly **does not certify full
source coverage**. Truncation at a boundary that the demuxer treats as clean EOF may
be unobservable; matching container declarations also do not prove all camera captures
were present. Detected corruption/truncation fails; complete capture recovery is
never claimed. Native error diagnostics are suppressed, not retained unboundedly.

## Optional diagnostic exports

Use DiagnosticFrameExporter only inside a context manager with a **new explicit
output directory**, selected positive ordinals (1–1000) and optional PNG-byte budget
(default 64 MiB). PNGs use `frame_00000001.png`, never capture-date names. Other
frames are not written. Exclusive directory/file creation prevents reuse/overwrites;
one exporter cannot mix source scopes. PNG encoding uses standard-library zlib/struct.

`diagnostic-manifest.jsonl` records selected source/project/camera/stream/ordinal,
hash/size, exact rational timing, dimensions, orientation and pixel format, with
capture_timestamp null. It contains no private source names or paths. The PNG budget
excludes the small manifest, bounded by the selected ordinal count. A failed export
can leave incomplete diagnostic files; they are not dataset publication and manifest
membership only records successful writes. No source or permanent dataset is modified.
Generated outputs belong in ignored scratch/results, never tracked source files.

## Next boundary

`feat/timestamp-recognition` may later consume provisional frame records using
versioned camera profiles and retain raw OCR candidate evidence. Date/hour recognition
must be separate from validation/promotion; missing dates/camera times remain unknown.
DE/EN/TR messages and Light/Dark/System compatibility remain mandatory for future
application-facing features. No timestamp feature is started by this implementation.
