# ADR-007: Timestamp provenance and validation

Status: Accepted (explicit evidence constraint). Date: 2026-12-04.

## Context

The pilot indicates hour-only OCR can help initial dataset construction, but an
hour alone supplies neither a date nor an exact instant. Duplicate frames, camera
clock errors, DST and OCR contradictions can create plausible false timestamps.

## Decision

Keep raw observations, candidate values, validation reasons and source/method/profile
references. Accept only evidence-backed dates/hours; uncertain/conflicting values
stay in review. Never invent missing date/time, borrow a neighboring timestamp or
interpret video PTS as capture time. Separate local hourly slot from optional exact
capture timestamp and its precision. Resolve offsets/folds explicitly; never guess
DST order. Manual corrections require actor, reason, evidence and preserved history.

## Consequences

More records may require human review rather than false automatic completion.
Timestamp filenames cannot be the evidence source. Missing noon captures are visible
and alternatives explicitly selected. Pilot results are hypotheses for validation,
not acceptance thresholds or production accuracy. The specific evidence-ranking
policy and OCR acceptance thresholds remain unconfirmed.

Alternatives: infer dates from filenames/mtime/current date, trust OCR confidence
alone, force every frame into a complete timeline (fabricates certainty).
Traceability: FR-ING-004/005/009/010, FR-DAT-001/003/005, FR-APP-003;
see [research summary](../research/ocr-experiments.md).


Implementation note (2026-12-10): FR-VAL-001–008 implement review-first decisions,
IANA slot ambiguity, explicit human correction history and bounded temporal checks.
ADR-010 documents the proposed experimental consistency policy and its valid-wrong
hour limitation. No empirical OCR threshold or production publication policy has
been accepted; original recognition evidence remains unverified.


## Construction-information direction amendment (2026-12-10)

[ADR-011](ADR-011-local-construction-event-slice.md) adds an existing-archive visual
observation/event slice. Comprehensive storage and full timestamp recognition are
not prerequisites for daily construction information. Reviewed date-only mappings
and reliable optional hour/exact supplied times retain their provenance. The original
requirements/limits of this ADR remain; no OCR ground-truth or deployment claim is
inferred and no existing profile hash is changed.
