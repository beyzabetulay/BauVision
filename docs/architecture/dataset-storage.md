# Dataset and storage specification

Status: **Proposed** (ADR-003). This specification defines implementation acceptance
targets for FR-ING-003–010 and FR-DAT-001–009; it is not implemented in the foundation.
Schema version 1 below needs review before comprehensive dataset pipeline work.
The construction-event slice reuses an existing image directory with a small local
result/cache store; it does not implement this master dataset. Day-only reviewed
observations and optional reliable exact times are supported without requiring hour
OCR. See [construction events](construction-events.md) and ADR-011. This specification
is retained as a deferred design, not the next mandatory product prerequisite.

## Invariants

- Originals are immutable; record SHA-256, byte length, safe source ID and media
  type. Display filenames are metadata, never trusted filesystem destinations.
- Project and camera scope accompanies every source, record, job and lookup.
- Every enumerated frame has exactly one disposition and all contributing source
  references survive deduplication. No undocumented frame sampling or filtering.
- A video presentation timestamp is a media position, not a capture date/time.
- Only validated evidence or an audited manual decision can assign a capture slot.
  Unknown dates/hours remain unknown; neighboring frames and mtimes cannot fill them.
- Hourly slot precision is distinct from exact capture precision. Missing slots are
  report entries, never synthetic captures or fabricated images.
- Published datasets are immutable. Reprocessing or review changes create revisions.

## Proposed filesystem layout

All paths below are under an explicitly configured, company-controlled storage
root. For synthetic development the root must remain inside this workspace.

```text
storage/
  projects/<project_id>/cameras/<camera_id>/
    sources/<source_sha256>/original.<validated_extension>
    images/<year>/<month>/<slot_filename>.png
    review-assets/<content_sha256>.png
    datasets/<revision_id>/
      manifest.jsonl
      run.json
      profile.toml
      missing-slots.jsonl
      subsets/daily/<local_date>.json
      subsets/weekly/<iso_week_year>-W<week>.json
    staging/<job_id>/
```

Images are a camera-scoped immutable master store shared across revisions. Dataset
and subset manifests reference master image IDs/relative paths; daily/weekly subset
generation copies no image bytes. Prefer reference manifests over symlinks/hardlinks
for Windows portability and authorization clarity. Explicit user exports may copy
selected payloads, with scope/revision recorded. Review assets lack trusted slot
names and are never served as verified master captures.

Use normalized internal IDs (foundation profile IDs allow lowercase ASCII letters,
digits, `_` and `-`, maximum 64 characters). Reject traversal, absolute paths and
symlink escapes after resolution at the storage boundary. Storage adapters must
also test Windows reserved names/device paths and path-length constraints; the
foundation identifier validation alone is not a storage security guarantee. Archive
members have separately enforced extraction limits and normalized safe names.

## Timestamp model and filenames

Store separate fields for local date/hour slot, IANA zone, offset/fold when resolved,
precision and optional exact capture timestamp. A filename such as
`2026-05-08_12-00.png` denotes the local hourly slot `[12:00, 13:00)`, not proof of an
image taken at exactly 12:00:00. Display “12:00 hourly slot” when precision is hourly.
If exact evidence says 12:07:42, keep that value and its evidence separately without
changing the meaning of the slot filename.

For an unambiguous single image, use the simple timestamp filename. When the local
hour repeats at DST fallback, use explicit offset suffixes, for example synthetic
`2026-10-25_02-00__utc+0200.png` and
`2026-10-25_02-00__utc+0100.png` in Europe/Berlin. The UTC instants and fold metadata
remain distinct. An unresolved fold cannot be resolved from sort order; it enters
review. At spring transition, nonexistent local slots are marked
`not_scheduled_dst`, not missing captures. Expected windows use the camera zone and
record the time-zone database version.

When distinct contents compete for the same resolved slot, preserve the first
immutable payload and add `__sha256-<full_digest>` to subsequent names (after an
offset suffix if applicable). Candidate ordering for a new build is stable by source
hash and source locator. Reuse an existing named object only after content/hash
verification; exclusive creation prevents concurrent overwrites. Filenames are
storage labels, not stable identity. Logical dataset equality uses IDs/hashes/slots,
not which candidate obtained the simple filename first. In the exceptional event
of equal digest but unequal payloads, fail with an integrity conflict and retain
staging for investigation; do not overwrite or silently alias.

Different verified times with identical pixels remain distinct capture records.
They may reference the same immutable bytes if the storage index supports aliases;
pixel equality does not prove they are the same capture. Duplicate file bytes,
duplicate decoded pixels, repeated capture evidence and slot collisions are separate
facts. Do not use approximate image similarity to discard potential captures.

## Version-1 manifest contract (proposed)

Each JSONL line is a frame record, including nonselected/review/excluded frames.
Run/source metadata may be referenced by immutable IDs to avoid repeated payloads.
All dates/times use explicit ISO values, with UTC instants marked `Z` or offsets.
Null means unknown; never serialize a guessed value as verified.

| Field group | Required information |
| --- | --- |
| Schema and identity | `schema_version`, stable `frame_id`, `project_id`, `camera_id`, `revision_id`, `run_id` |
| Source | `source_id`, `source_sha256`, source byte length/type, original display name stored privately |
| Frame locator | Video stream index, decoded frame ordinal and rational PTS/time base (nullable if unavailable); or image/archive member index and safe member identity |
| Content | Encoded image hash, decoded-pixel hash with canonical pixel encoding, dimensions, image ID/path if persisted; null for undecodable items |
| Timestamp evidence | Raw OCR observations in protected storage, method/PSM/preprocessing versions, region/profile hash, candidates, validation reasons and source of date/hour evidence |
| Capture slot | Nullable local date/hour, IANA zone, offset minutes, fold, UTC slot start when resolved, precision (`hour` or finer); UTC slot boundary is not exact capture time |
| Exact capture | Nullable exact timestamp and recorded precision/source; leave null for hour-only evidence, never fill seconds with zero as a factual capture instant |
| Disposition | Exactly one of `verified`, `review_pending`, `duplicate_reference`, `excluded`; reason codes, canonical reference where appropriate, review decision revision |
| Quality/selection | Quality flags, collision-group ID, selection policy/version, whether selected for master and any representative frame reference |
| Audit | Creation/run identity, pipeline/tool versions, reviewer decision reference; audit clocks are distinct from capture timestamps |

Stable frame IDs derive from source identity plus locator under a documented
canonical encoding, not filesystem order. Re-encoding changes image hash and may
change the revision even for equal pixels. Tool/language-data versions are part of
reproducibility. Sensitive OCR observations must not leak into routine logs or
unrestricted report exports.

`run.json` inventories sources, decode errors, observed/expected counts, effective
profile hash, native/Python library versions, code version or source-tree digest,
review revision, start/end audit times and run result. A dataset's normalized digest
excludes volatile run IDs, revision IDs, audit times, physical filenames and storage
paths; it sorts by stable frame IDs and includes source/profile/tool identities,
semantic decisions and image hashes. Compute the digest before assigning the
revision ID, avoiding a circular digest definition. Changed review decisions alter
the digest. The canonical encoding must be finalized before pipeline implementation.

## Frame accounting and unknown coverage

For successfully enumerated decoded frames:

```text
enumerated = verified + review_pending + duplicate_reference + excluded
```

Every frame ordinal occurs once. A duplicate reference links to its canonical record
without erasing its source locator. A repeated pixel image at another verified
capture time is still independently represented. Dispositions and selected-master
counts are separate totals.

Decoder failures and unenumerable ranges are source-level errors with known frame
locators/ranges where possible. If expected source-frame count cannot be known,
coverage is `unknown`/`incomplete`; never report 100% recovery based only on decoded
frames. Videos can omit original source captures before ingestion; the pipeline
cannot claim to recover unavailable captures. Frame grouping into capture events
must be explicit, evidence-backed and reversible through manifest references.

## Expected slots, daily/weekly selection and review

Expected slots require camera-local active dates, capture cadence, operating windows
and zone. Without an approved observation window, report observed coverage and
`expected_unknown` rather than inferring the site's schedule from first/last images.
For each expected slot report verified count, pending candidates, collisions and
source/decode issues. Pending candidates do not prove verified coverage. Distinguish
`verified`, `missing`, `review_pending`, `conflict`, `not_scheduled` and
`not_scheduled_dst`; a verified slot can also have a collision/review warning.

Daily subsets default to preferred hour 12:00. If absent, emit missing membership
plus explicitly labeled alternatives; never silently select a nearest time. An
employee-selected alternative records actor, requested slot, actual selected frame
and reason. A slot with multiple eligible images requires a versioned deterministic
selection policy or review. Weekly subsets use camera-local ISO week-year boundaries
and reference daily/frame IDs; no image duplication. Local midnight/year boundaries
and repeated hours require dedicated synthetic tests.

The review queue is an application index over unresolved records and append-only
decisions. Corrections record previous/corrected candidates, evidence, actor, reason
and audit time, and produce a new dataset revision. Source observations stay intact.
Conflicting concurrent decisions require expected-revision checks, not last-write
wins. A later correction must not mutate already exported manifests.

## Safe reprocessing and recovery

Compute a processing key from source inventory/hashes, effective profile, pipeline
and tool versions, selection rules and review revision. A matching completed key
may reuse a verified dataset after integrity checks. New keys create new revisions;
failed/staging revisions are never served as active datasets.

Write temporary files in the same filesystem as final artifacts, validate hashes,
flush according to the approved durability policy and publish a complete marker
atomically. Atomic rename/durability behavior must be tested on the chosen Windows
and Linux filesystems. Coordinate exclusive image/revision claims; never use an
overwrite-enabled rename for a competing image. Active pointer/index updates happen
only after complete publication. Database/file recovery reconciles partial markers
without exposing unverified revisions. Cancellation, disk-full and concurrent-write
tests are mandatory before pipeline acceptance. Garbage collection of orphan assets
is a future audited operation subject to retention and reference checks.

Original media, published manifests, profile snapshots, review/audit records and
master payloads belong in the backup set. Restore tests verify both hashes and
cross-references. Retention, quotas, archive formats, final schema representation
and company storage platform remain open decisions.

## Implemented validation boundary (storage still proposed)

FR-VAL-001–008 now supply an immutable decision/slot contract, documented in
[timestamp-validation](timestamp-validation.md). A resolved slot key includes project,
camera, IANA zone, civil date/hour, precision, fold and UTC offset. Unresolved folds
have no resolved key; nonexistent/unsupported local-hour mappings cannot be published.
Derived UTC hour labels describe slot boundaries only, not exact capture instants.
Distinct contents/frames can share a slot; storage must retain source/stream/ordinal
and content identities separately and use exclusive collision-safe writes.

A policy VALIDATED disposition is acceptance under the named provisional policy or
an audited human action, not ground truth or permission to publish company datasets.
Future publication must enforce an approved independent evaluation/policy gate,
completed source integrity checks and review history. Buffered/emitted streaming
results are provisional until the outer run succeeds. Implementing this contract
adds no filesystem image store, manifest persistence, deduplication or publication.
