# ADR-010: Conservative timestamp validation and auditable review

Status: **Proposed** — implemented development policy, pending independent company
evaluation and product/engineering approval before real dataset reliance.
Date: 2026-12-10. Traceability: FR-VAL-001–008, ADR-007/009, FR-DAT-003.

Consume existing immutable recognition evidence. Keep source/profile/frame identities,
raw evidence references and append-only decision revisions. Use four dispositions:
validated under a named policy, review required, unrecognized and rejected. Default
policy requires review. Explicit experimental consistency acceptance requires complete
unique date/hour/weekday evidence, independent weekday consistency, configured date
bounds/cadence and a unique feasible local slot. It can still accept a valid wrong
hour; neither confidence nor repeated Tesseract PSM agreement verifies correctness.

Bound candidate combinations, sequence context and streaming buffers. Only a caller
assertion establishes source chronology. Repeats and possible gaps remain observations,
not deduplicated events or fabricated captures. Unknown/conflicting/DST-ambiguous
intermediate observations break continuity. Temporal context may demote acceptance,
never create timestamps or promote candidates. Sources remain chronologically isolated.

Keep civil hour separate from resolved fold/offset slot identity and derived UTC slot
boundaries. Never invent camera minute/second precision or exact instants. Use pinned
IANA data; unresolved DST folds enter review. Explicit human review records actor,
audit time, reason, supporting evidence and corrections separately from OCR.

Evaluation labels score already-returned recognition and validation only. Grouped
capture-event denominators avoid repeated-frame inflation; civil date/hour scores
cannot claim fold accuracy. The native synthetic pipeline and unit tests establish
contracts, not production OCR accuracy. No persistent review database, frontend,
dataset publication or external processing is introduced.

Alternatives rejected: voting/confidence thresholds without calibration; borrowing
neighboring timestamps; inferring chronology from PTS; silently choosing DST folds;
retrofitting schema-2 camera hashes with policy settings. A separate versioned policy
keeps recognition provenance stable and permits evaluation against a frozen policy.
See [validation specification](../architecture/timestamp-validation.md).


## Construction-information direction amendment (2026-12-10)

[ADR-011](ADR-011-local-construction-event-slice.md) adds an existing-archive visual
observation/event slice. Comprehensive storage and full timestamp recognition are
not prerequisites for daily construction information. Reviewed date-only mappings
and reliable optional hour/exact supplied times retain their provenance. The original
requirements/limits of this ADR remain; no OCR ground-truth or deployment claim is
inferred and no existing profile hash is changed.
