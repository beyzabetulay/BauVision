# Timestamp validation engine

Status: implemented development contract on `feat/timestamp-validation`, based on
recognition closure `f2294bb`. No production accuracy or publication approval.
Traceability: FR-VAL-001–008, partial FR-ING-005/007/009/010/011, FR-DAT-003.

## Interfaces and responsibilities

The `timestamps/validation` package consumes immutable `FrameEvidence`; it does not
redesign recognition or import application/database code. `contracts.py` holds typed
civil hours, slots, checks, source bindings, decisions and revisions; `policy.py`
loads bounded versioned TOML; `engine.py` checks evidence and candidate combinations;
`slots.py` analyzes pinned IANA rules; `temporal.py` maintains bounded context;
`review.py` appends human actions; `streaming.py` composes existing interfaces.
`evaluation.py` is evaluation-only, imported by the benchmark, never runtime policy.

```python
from baufortschritt.timestamps.validation import (
    ExpectedSource, TimestampValidator, ValidationPolicy, run_validated_video,
)
validator = TimestampValidator(profile, ValidationPolicy(),
                               ExpectedSource.from_registration(registration))
decision = validator.validate(recognition_evidence)
# Sequential streaming; source chronology is UNTRUSTED unless explicitly declared:
result = run_validated_video(ingestor, local_source, registration, recognizer,
                             profile, ValidationPolicy(), save_provisional_decision)
```

A decision retains the original full evidence object and its SHA-256 reference,
source registration ID/content SHA-256/size, project/camera, ordinal/stream, profile
schema/digest, media PTS/time base, candidate assessments, checks, policy version/digest,
proposed and selected civil hour, ambiguity and immutable revision history. The full
evidence preserves each original candidate, raw TSV/text, recipe and tool reference.
Registered profile bindings are checked against both selected configuration and
recognition. An explicit still-image evaluation binding is not a video registration.
Digests detect mismatched records; they are not signatures or authorization proofs.

## States and checks

| State | Meaning |
| --- | --- |
| VALIDATED | Accepted by the named policy or explicit human action; never guaranteed ground truth |
| REVIEW_REQUIRED | Plausible/incomplete/conflicting or insufficient evidence; selected remains null |
| UNRECOGNIZED | Neither date nor hour has a usable parsed candidate; raw attempts survive |
| REJECTED | Identity/recipe mismatch or every complete candidate combination fails a configured check; record is retained |

Gregorian dates and hours are typed (`date`, integer 0–23). Invalid OCR date/hour
strings remain malformed raw attempts, rather than becoming invalid typed dates.
Partial date-only/hour-only evidence enters review; no date or hour is borrowed.
Checks include inclusive optional expected date bounds, configured civil-hour cadence
and phase, optional independent OCR weekday against Monday-to-Sunday tokens,
profile/project/camera/source/fingerprint/stream/recipe binding, completion and IANA
slot feasibility. Missing weekday is unknown, not a synthetic calculated OCR token.
Calendar-derived weekday is used only for comparison with independently parsed text.

Validation v1 supports precision `hour` and daily civil-hour lattices with intervals
60, 120, 180, 240, 360, 480, 720 or 1440 minutes and an explicit anchor hour (default
0). Other intervals/precision fail configuration explicitly. Recognition still accepts
other whole-hour intervals for evidence generation; validation does not silently
reinterpret them. Daily reference hour remains a future sampling preference, not the
cadence phase. Operating windows/expected dataset coverage remain future work.

Machine-readable reasons are defined by `Reason` in contracts.py. They distinguish
missing/incomplete evidence, conflicts, calendar/hour/range/weekday/cadence failures,
source/profile/recipe mismatches, candidate limits, DST ambiguity/nonexistence,
unsupported zone mappings, repeats, possible gaps, non-monotonic observations/locators,
untrusted chronology, unknown/evicted context, partial runs and explicit human actions.
Each check is pass/fail/unknown. Invalid and valid-looking wrong candidates are distinct.

## Conservative policy v1

`review_only` is the default even when every plausibility check passes. It never
selects a machine candidate. No confidence threshold, simple majority or PSM ranking
exists. Every distinct date/hour combination is retained up to `max_candidates`
(default 64, maximum 1024); exceeding the bound enters review while preserving all
original field candidates. Conflicts always block automatic acceptance even when only
one combination passes checks. A proposal exists only for a single valid combination.

Explicit experimental `provisional_consistency` requires inclusive expected date
bounds, completed recognition with every configured field/attempt parsed and minimum
attempt counts met, a unique date/hour and unique independently OCR'd weekday, matching
weekday/date, cadence/range checks and a single feasible zone occurrence. It accepts
under this named consistency policy only. The weekday corroborates the date, **not
the hour**. Even this policy can accept an incorrect hour such as 22 instead of 12.
Regression tests deliberately preserve that limitation. PSM-8/13 agreement and
Tesseract confidence are never treated as independent correctness confirmation.

These are provisional engineering rules, not empirically calibrated acceptance
thresholds. Independent company-data evaluation by the user remains mandatory before
relying on automatic decisions for real dataset publication. No dataset is published.

## Temporal context

`TemporalValidator` keeps one preceding usable observation per scoped
source/fingerprint/profile/stream, with an LRU cap (`context_sources`, default 16).
The caller must explicitly assert camera chronology via `ordered_sources`; presentation
ordinals and PTS alone do not establish it. Different registered sources are isolated;
no concatenated-source ordering or overlap is inferred. Ordinals must increase within
an explicitly ordered context. Repeated timestamps may represent the same capture
event but do not merge records, deduplicate images or prove an event identity.

Unique feasible candidates supply observations, including review-only proposals;
they are hypotheses rather than verified coverage. Unknown/conflicting/ambiguous
observations break continuity. Checks flag backwards slots and possible interval gaps,
with observed span and possible missing-interval counts. They never generate timestamp
values or missing-frame records. Gaps and chronology failures can demote automatic
acceptance to review; temporal agreement never promotes a candidate. The immediately
preceding observation is used even after a challenge; no convenient anchor is silently
substituted. Checks are causal: earlier emitted decisions are not retroactively changed.
A frame with a manual correction uses its explicitly reviewed slot for context.

## IANA timezone and storage boundary

The configured camera zone uses pinned `tzdata`, matching profile validation, not the
host timezone/browser. `CivilHour` contains only date/hour. `CaptureSlot` adds scope,
zone, precision, zone database version and feasible fold/offset occurrences. UTC date/
hour values describe derived **slot boundaries**, never a camera capture instant.
No capture minute/second is invented. Exact capture time remains unavailable.

Europe/Berlin spring 2026-03-29 hour 02 has no occurrence and is rejected. Autumn
2026-10-25 hour 02 preserves both folds/offsets and stays in review. A resolved key is
available only for one occurrence and includes project/camera/zone/date/hour/precision/
fold/offset. It is not a filename or image ID: distinct payloads in one slot must remain
separate in future storage. Ambiguous hours have no resolved key. Human fold selection
requires an explicit independent evidence reference. Partial-hour offsets/transitions
and date-edge mappings that cannot be represented by this UTC-hour contract fail as
`unsupported_subhour_zone_transition`; they are not mislabeled as nonexistent DST.
The slot contract is deliberately narrower than every historical IANA transition.

## Manual review and streaming

`ReviewRequest` exposes reason, original candidates/conflicts, frame and optional
proposal. `HumanAction` requires review ID, reviewer reference, explicit UTC **audit**
time and reason. Approval selects an existing valid OCR candidate; correction supplies
its own civil hour and supporting evidence reference. Rejection selects nothing.
Corrections remain separate from OCR and pass calendar/range/cadence/zone checks.
Identity/recipe mismatches cannot be approved through this interface. Fold resolution
requires independent human evidence; an impossible local hour cannot be approved.
Every appended revision links the preceding decision digest; all original revisions
and OCR remain unchanged. No database or review screen is implemented.

`ValidationConsumer` is an incremental evidence sink for `RecognitionConsumer`. It
buffers one decision, applies bounded temporal checks, emits through a caller sink,
and must be finalized using the outer ingestion state. Terminal partial recognition
evidence is retained even when the shared token was cancelled during OCR. `run_validated_video` does
this around existing `VideoIngestor` integrity checks. Partial/cancelled/failed runs
flush buffered decisions with a partial-run reason, except a failed sink is never
retried because its side effects are unknown. Progress/sink/runtime failures are
explicit sanitized codes. Already emitted decisions remain provisional until the
entire run completes; cancellation cannot retroactively roll back external sinks.

Progress counts satisfy `received = emitted + buffered + failed_frames`; emitted
counts equal validated + rejected + unrecognized + review_required. Failed sink
records stay buffered and unconfirmed, with no silent retry. Finalization clears
context. Cancellation is cooperative between synchronous stages; it cannot hard
interrupt arbitrary native C calls. No executor/job broker is added. These counts
are dispositions and processing coverage, not accuracy.

See the [independent evaluation guide](../user-guide/ocr-validation.md). The benchmark
scores standalone frame policy separately; still-image CSV order and manual grouping
labels never become runtime temporal evidence. Sequence behavior has separate
synthetic unit/native video integration evidence.


## Construction-observation integration boundary

This module is supporting infrastructure, not a mandatory prerequisite for visual
construction analysis. The [event archive adapter](construction-events.md) accepts
explicitly reviewed day-only/optional-hour/exact mappings without invoking OCR.
No OCR tuning, new weekday requirement or inferred camera time is introduced. Its
exact manually supplied minutes/seconds are outside this module's hour-only policy.
