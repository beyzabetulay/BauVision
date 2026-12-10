# Configurable timestamp recognition evidence

Implemented on `feat/timestamp-recognition` from merged video ingestion `0e314cb`;
reviewed and fast-forwarded into main at `f2294bb`.
Recognition generates evidence; the separate
[validation layer](timestamp-validation.md) now implements policy decisions, DST/sequence
checks and manual contracts. Temporal correction and permanent datasets remain future work.

## Modules and interface

| Module | Responsibility |
| --- | --- |
| core/ocr_config.py | Immutable versioned strategy/parameter/limit settings, no native dependencies |
| timestamps/models.py | Grayscale image, raw response/word confidence, attempts, candidates and frame evidence |
| roi.py | Bounded immutable crops in original coded RGB24 coordinates, RGB-to-gray |
| preprocessing.py | Configurable crop transforms and in-memory PNG encoding |
| tesseract.py | Injectable local bounded pipe runner, native timeout/cancellation, TSV and language/version discovery |
| recognition.py | Independent field parsing, primary/fallback or exhaustive evidence, streaming consumer/metrics |
| evidence.py | Explicit local evidence serialization with exact rational/decimal values |
| benchmark.py | User-operated image/CSV evaluation; truth only scores already-generated evidence |

Optional `ocr` extra pins the already-installed NumPy 2.5.5 and OpenCV Headless
5.1.0.95. No duplicate GUI OpenCV installation, Pillow/pytesseract dependency or
registry access was added. Tesseract 5.5.5 and English data were already installed.
Base engine/profile/recognition imports work with image/native/application libraries
blocked. Real OCR calls need the optional libraries and trusted local executable.

```python
from baufortschritt.timestamps import TimestampRecognizer, RecognitionConsumer

evidence = TimestampRecognizer().recognize(decoded_frame, schema2_profile)
# Or pass this consumer and the same CancellationToken to VideoIngestor.run:
consumer = RecognitionConsumer(recognizer, schema2_profile, save_provisional_evidence,
                               cancellation=token, on_progress=report_recognition)
```

An injected backend implements `recognize(GrayImage, OcrStrategy, RecognitionLimits,
CancellationToken) -> OcrResponse`, or raises a sanitized InventoryError. No backend
receives labels or access to research scripts. Consumer sinks own provisional side
effects; evidence is streamed rather than accumulated. Failure/cancellation evidence
is sent to the sink before stopping the run. Typed consumer cancellation now propagates
through VideoIngestor as cancelled even if callers did not share the token instance.
All future application-facing messages require DE/EN/TR and shared Light/Dark/System.

## Coordinates, transformations and evidence

ROI rectangles are camera configuration in **coded-image** coordinates. Pixel bytes
are never modified. A NumPy view references the RGB24 frame without a full-frame
copy; conversion/processing copies only the small crop. Invalid bounds and excessive
areas fail before processing, not clamping. Display rotation/reflection hints are not
applied; profiles must address the coded frame. Any future orientation transform must
be explicit with provenance. Tesseract word boxes are in processed-crop coordinates;
original ROI, scale and method parameters preserve their relationship to the frame.

Each FrameEvidence preserves frame provenance (SourceId, content SHA-256/size,
project/camera, stream index, one-based ordinal), optional video PTS/time base and
the canonical schema/profile reference, original width/height and coded-orientation
hint. Standalone evidence can check ROI coordinates against actual decoded geometry.
Each attempt keeps field, original ROI,
complete strategy parameters/PSM/language, elapsed duration, engine version when
available, raw TSV, extracted word text, confidence/boxes, candidate and failure code.
Pixel buffers are not serialized into recognition evidence.

Raw TSV is retained exactly after strict UTF-8 decoding. `raw_text` is the TSV word
text joined with spaces/newlines according to TSV line identities; this is explicitly
derived text, not the separate Tesseract TXT format. Candidate normalization only
trims outer whitespace; raw strings are untouched. No O→0 repair or padding occurs.

Hour candidates require exactly two ASCII digits in 00–23. A solitary `7` remains
malformed and cannot mean 07 or 17. Date candidates require exact configured numeric
width/separators and a parseable calendar date; that is parsing, not proof it is the
camera's true date. Weekday tokens are independently recognized; date-derived weekday
is never inserted as OCR evidence. Minutes/seconds/full time are unsupported; no zero
minutes or finer capture precision is fabricated. Media PTS never supplies capture time.

Attempt states distinguish parsed, empty, malformed, execution_failed and cancelled.
Field states distinguish unverified candidates, conflicting candidates, empty,
malformed, execution_failed and incomplete. Every attempt survives, including
duplicate/equal values; a separate candidate view groups distinct values without
discarding raw evidence. Every Candidate has `verified=False`. A completed recognition
strategy does not mean a verified timestamp, high accuracy or even a nonempty result.

## Strategy and confidence

Default primary_fallback always collects at least minimum_attempts (at least two),
even for a plausible primary result. Matching parsed evidence can stop additional
configured fallbacks after that minimum; errors, empty/malformed results or disagreement
continue through remaining configured strategies/budget. Exhaustive mode runs all
configured entries; it is not every theoretical Cartesian combination of methods/PSMs.
Neither mode selects a winning candidate or declares agreement independent verification.

PSM 8 and 13 share Tesseract and preprocessing biases. In the native dark synthetic
fixture both returned valid-looking **22** for rendered **12** on the installed
toolchain. An explicitly added grayscale/PSM-7 diagnostic attempt recovered 12 and
exposed the conflict. This is failure-handling evidence, not a production accuracy
claim. Three light/mid/gradient fixtures also exercised real OCR; a synthetic video
test carries two sequential frames through decoding and recognition with PTS intact.

Tesseract TSV confidence is a tool score per word (usually 0–100), not calibrated
probability of a correct camera timestamp. -1 maps to unavailable confidence.
Malformed/nonfinite/out-of-range scores fail structured parsing. Confidence never
promotes, repairs, selects or suppresses candidates here.

## Execution and resource management

Tesseract receives memory PNG bytes via stdin and returns TSV via stdout; no persistent
temporary images are created per OCR call. Argument arrays use shell=False, numeric
PSM and validated language/whitelist values. Executable configuration is private in
repr. Version/language discovery is cached per backend; missing executable/language,
invalid input/encoding, malformed output, nonzero exit, timeout and cancellation are
classified without command/source paths or native stderr in errors/general logs.

The runner drains both output pipes concurrently with fixed-size blocks, retains at
most the stdout limit, discards bounded stderr diagnostics and kills/reaps the child
on excess output, timeout or cancellation. Pipes/I/O threads close on exit. Calls
are sequential; there is no unbounded task queue or per-frame subprocess fan-out.
Three short-lived I/O threads drain/write one child, not parallel OCR engines.

Crop/processed pixel caps and max attempts constrain work. The frame deadline is
cooperative between transforms/OCR calls; an individual native call also has its own
timeout. A version/language-discovery call can finish after the frame budget; the
frame is then incomplete, not successful. OpenCV C calls, native allocations and
malicious child descendants are not a hard sandbox. Trusted provisioning, approved
roots and future production worker isolation remain requirements.

RecognitionProgress reports frames, attempts, parsed/empty/malformed results,
conflicting fields (including partial conflicts), execution failures and elapsed
recognition time/state. These are counts/coverage, never accuracy without labels.
Successful frame consumption leaves consumer state running: only the outer ingestion
run knows EOF and can report whole-run completion. FrameEvidence completion means
that frame's configured recognition strategy finished; failure/cancellation stops
the consumer immediately with partial evidence retained.
Video ingestion separately reports decoder, consumer and overall durations. Its
default 300-second decoder budget excludes synchronous OCR; overall deadlines are
explicitly configured. No resource protection is disabled to make benchmarks pass.

## Independent evaluation and next boundary

See [User-operated independent OCR validation](../user-guide/ocr-validation.md) for
exact commands, CSV schema, per-method/per-frame/unique-slot denominators, label
separation and local-only outputs. The runner supports PNG/JPEG still images only;
it is not recursive archive/video import. Native image decode caps are not hostile
image-bomb protection. Evaluation wraps still images with explicit evaluation IDs,
ordinal 1/stream index 0 as conventions, and unknown PTS; these are not claimed video
registrations or invented capture metadata.

The separate `timestamps/validation` package now consumes these immutable candidates,
keeps explicit uncertainty and supports review/provisional policy decisions. The
benchmark optionally accepts `--validation-policy` for separate post-decision scoring;
without it, recognition-only behavior and null automatic accuracy remain compatible.
Company multi-month/nighttime evaluation and production acceptance remain open. No
missing-time filling, temporal correction or dataset publication is implemented.


## Construction-observation integration boundary

This module is supporting infrastructure, not a mandatory prerequisite for visual
construction analysis. The [event archive adapter](construction-events.md) accepts
explicitly reviewed day-only/optional-hour/exact mappings without invoking OCR.
No OCR tuning, new weekday requirement or inferred camera time is introduced. Its
exact manually supplied minutes/seconds are outside this module's hour-only policy.
