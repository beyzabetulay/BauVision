# Construction observations and daily event timeline

Implemented scope: FR-EVT-001–009, partial FR-ANA-001/004/005/006,
NFR-MNT/FILE/ERR/I18N/UX/EXT. This is a local research application slice, not a
certified schedule, general detector validation or multi-user deployment.

## Processing and application boundaries

```mermaid
flowchart LR
    Archive[Existing PNG/JPEG archive and frame index] --> Pipeline[Sequential local analysis CLI]
    Dates[Explicitly reviewed observation dates] --> Pipeline
    Config[Versioned detector configuration] --> Pipeline
    Pipeline --> Detector[Configured red crane mast detector]
    Detector --> Observations[Image observations and measured features]
    Observations --> Temporal[Appearance candidates and daily aggregation]
    Temporal --> Results[Local immutable result snapshots and audit revisions]
    Results --> API[Scoped loopback FastAPI adapter]
    API --> Diary[Bautagebuch and daily Ist-Gantt]
```

Engine modules under `src/baufortschritt/events` import no application, framework,
ORM or experiment code. `detector.Detector` exposes identity/version, supported
observation/event types, configuration digest and `analyze(rgb, visibility_reviewed)`.
The crane adapter imports optional native libraries lazily. Raw RGB observations
are separate from temporal candidates and human statements. No native buffers are
retained across the image loop. The engine is independent of an executor.

| Module | Responsibility |
| --- | --- |
| `models.py` | Immutable observation/time/image/event contracts, canonical digests and sanitized errors |
| `archive.py` | Bounded CSV/index loading, safe relative references, integrity checks, header-limited image decode |
| `detector.py`, `detectors/crane.py` | Small protocol and actual CPU HSV feature extraction |
| `temporal.py` | Explicit chronology, repeated-image/group accounting and conservative appearance interval |
| `aggregation.py` | Daily counts, conflicts, configured expectations and unresolved observation references |
| `pipeline.py` | Sparse/interval selection, cache use, sequential processing, cooperative cancellation and accounting |
| `storage.py` | Exclusive complete-file publication, integrity envelopes and append-only review revisions |
| `cli.py`, `demo.py` | Operator commands and reproducible synthetic inputs through the same pipeline |

## Existing images and operational dates

The archive index has exactly
`frame_id,filename,pts,time_base_num,time_base_den,pts_seconds,width,height`.
Frame IDs remain unchanged; image IDs identify scoped source/archive locators.
Encoded-image SHA-256 identifies actual bytes. Observation identity additionally
binds index/content/date-mapping/detector/configuration and result semantics.
The index SHA is an **index fingerprint**, not a fabricated source-video hash.
An optional supplied source fingerprint remains separate. Rational PTS/time base
and original dimensions survive ingestion. PTS/ordinal/FPS never supply camera dates.

Operational date CSV requires `image_ref,date,review_reference`; optional fields are
`hour,exact_timestamp,capture_group,visibility_reviewed,source_order,unresolved_candidate`.
References match the frame index's relative filename. Without a frame index, this
CSV itself enumerates an independently dated subset. Unmapped indexed images have
unknown dates; they are still eligible for analysis. Unknown date strings remain
separate candidates, never parsed/promoted by the detector.

Known days require an explicit review reference. Hour buckets are optional integers
0–23. Exact timestamps require an explicit offset valid in the configured pinned
IANA camera zone, matching the supplied civil day/hour; nonzero minutes/seconds
are retained. Hour-only ambiguous/nonexistent DST labels remain flagged, while
the day can still be useful. No zero-filled exact timestamp is generated. Existing
timestamp recognition/validation are unchanged supporting components; no weekday
OCR or complete timestamp is required for daily construction analysis.

`import-dates` requires `--accept-reviewed-dates` and a review reference to create a
**new operational mapping** from generic evaluation CSV. It never mutates the
evaluation source. Adoption is the operator's explicit statement, not an automatic
ground-truth certification. Labels do not enter detector feature extraction.

Relative references reject absolute/drive/traversal/control/backslash paths, and
shared source checks reject symlink escapes. PNG/JPEG are supported in coded
orientation (no implicit EXIF rotation). Inputs are read-only and hashed before/
after bounded reads. Native decoding is not a hostile-code sandbox; race-proof
immutable source storage, hard process isolation and production quotas remain open.

## Crane mast methodology and visibility

The configuration is separate from unchanged camera OCR schema versions. Normalized
rectangle `[x1,y1,x2,y2]` uses left/top inclusive and right/bottom exclusive image
coordinates, with floor/ceil conversion. Crop before HSV work; preserve master RGB.
OpenCV hue is 0–179. Two hue intervals, saturation/value bounds, band count, per-band
support ratio, overall red density, required bands, median-brightness range and
95th–5th percentile brightness contrast are configurable and included in the digest.

The synthetic defaults (1%/three bands for presence; at most 0.3%/two for negative
evidence) are provisional research parameters. Both presence and negative decisions
require brightness/contrast checks. Negative color evidence additionally needs
per-image `visibility_reviewed=true` to become ABSENT; otherwise it is UNKNOWN.
That flag must come from operator inspection, not brightness or absence of red.
Even reviewed visibility/contrast cannot establish universal reliable absence.
Storm, occlusion, color changes, similar red objects and camera movement remain risks.
An isolated negative never generates removal. Detected presence describes the
configured red mast, not parts delivery, installation start/completion or operation.

Diagnostics are opt-in for one registered image: ROI on the original view, binary
HSV mask, red-highlighted crop/band boundaries, features and original observation.
They use a new exclusive output directory, never crop/replace the archive and never
run automatically during an event API request. Original images are referenced.

## Temporal and daily semantics

Only `CRANE_MAST_FIRST_VISIBLE` is automatically generated. The current generic
appearance rule returns a review-required candidate once positive evidence exists;
its default persistence target is two independent supports. Insufficient persistence
is retained as a reason, not hidden. No automatic candidate becomes verified.

Different reviewed dates, unique local-hour buckets, exact supplied instants or
explicit reviewed capture groups can establish support groups. Identical encoded
image bytes count once, even when copied/relabelled; same capture groups count once.
Incompatible group/date associations and unknown independence remain explicit.
Byte identity is not a new approximate image-deduplication algorithm. Independently
establish groups for re-encoded copies and repeated video captures; unknown repeated
captures can still inflate apparent support if incorrectly labeled as independent.

Date order establishes cross-day chronology. Unique hours or exact instants may
order within a day. Otherwise only explicit `source_order` within the same source
permits chronology; index order/PTS alone do not. Conflicting/non-monotonic declared
order is flagged. An undated/unordered positive prevents a false absence lower
bound. The candidate retains last qualifying absence, first indexed dated positive,
supporting positive IDs, unknown IDs, gaps and evidence truncation reasons.
Its physical interpretation is `(last absence, first presence]`, with day precision
limiting the endpoints. If already visible at the beginning, the lower bound is
unknown; the engine does not assert installation during the available period.

Unknown observations remain UNKNOWN; this version does not smooth them into an
inferred continuing presence. Later negative conflicts are retained without removal
events. Multiple sources can be passed to the temporal function in one camera
scope; only reliable dates/times or independently declared per-source order bridge
their observations. The analysis CLI handles one archive/source per run.

Daily summaries count available/processed/PRESENT/ABSENT/UNKNOWN/unprocessed images.
PRESENT and ABSENT on the same day produce `conflict`, never a forced single state.
Undated observations remain in a separate list. Only configured expected bounds
create `missing` rows. Sparse-unselected images are `not_evaluated`, not absent.
Original decoder frames remain separate observations, not independent support units.

## Persistence, resource bounds and efficiency

Default analysis selects the first indexed observation per dated day; weekly mode
selects the first per ISO week. Unknown dates remain eligible unless an explicit
date filter excludes them with a reason. `all` plus `--start/--end` refines a selected
interval. Selection is a processing policy, not capture verification. Sparse modes
can miss short events/intra-day transitions. No adaptive scheduler is implemented.

Feature keys bind encoded image SHA, detector ID/version, full config digest,
reviewed visibility, coded RGB policy and actual library versions. Reuse avoids
native analysis/decode; bounded hashing still checks the requested existing image.
Date/source/run associations are rebound rather than cached as facts. Changing image
bytes, visibility or configuration invalidates the appropriate key. No filename-only
cache and no image-archive copy. API reads existing results; it never runs detectors.

Limits: 50,000 metadata rows, 16 MiB CSV, 32 MiB encoded image, 24 million pixels,
128 MiB result envelope, 1,000 runs, 10,000 audit revisions and bounded event evidence
(default 256). Images are sequential; bounded metadata lists remain in memory. The
API caches at most eight run snapshots and lists run directories, not archive images.
It is a small local store, not an unlimited dataset index or multi-worker database.

`results/cache/<key>.json`; `results/runs/<run_id>/run.json`, separate private
relative `evidence.json`, and immutable `revision-00000001.json` etc. Complete JSON
envelopes include schema and SHA-256. Temporary siblings are flushed/fsynced, then
published by an atomic exclusive hard link; existing destinations never overwrite.
Linux local-filesystem behavior is tested; Windows/network-filesystem durability,
directory fsync and crash/power-loss recovery are not certified. A failed publication
can leave an explicitly incomplete run directory, which the reader refuses.
No automatic destructive recovery or stale-lock deletion is performed.

Every frame is accounted: `available = processed + skipped`, with reasons including
sparse filtering, unavailable/decode/identity/cache failures or cancellation.
`processed` includes cache hits. Detector executions and their actual elapsed time
are separate from reused original per-observation analysis duration. Run elapsed
time currently ends before result serialization/publication. No speed/RAM guarantee
or measured detector accuracy is inferred from these counts. Cancellation and
progress are cooperative between images; synchronous native calls are not interrupted.
Partial/cancelled runs persist explicit unprocessed observations and are visibly marked.

## Reviews, API and timeline

Manual observations carry explicit human description/type/date (optional), reviewer,
reason and UTC audit time. Optional supplied activity bounds alone may yield an
activity bar. Reviews require the current revision, append immutable human history
under an exclusive lock and preserve original automatic observation/interval. A
correction changes the current confirmed day, never original OCR/pixels. Rejection
clears the current confirmed day while retaining earlier approvals in history.

`/api/v1/events/projects/{project}/cameras/{camera}/runs` lists analyses; append
`/{run}`, `/daily`, `/events`, `/events/{event}`, `/images/{image}`, or POST `/reviews`.
`/api/v1/events/configuration` lists authorized scope metadata without roots. No
browser path parameter selects files. Evidence must belong to this run/scope and
configured archive/source/zone binding; every image read rechecks its fingerprint.

Default backend remains synthetic. Explicit local TOML acknowledgment enables
authorized roots/results, with a separate local-operator catalog/notice for private
operation. Peer/Host/Origin checks, cross-site/forwarded-request rejection and a
custom JSON write header constrain loopback operation; writes are capped at 16 KiB.
No authentication or reviewer-identity proof exists. Do not bind Vite/API to a LAN,
reverse proxy/tunnel them, or deploy private data as an anonymous service. Local
operation is not enterprise authorization or production readiness.

DE/EN/TR Bautagebuch shows actual REST results, filters, daily counts, image sequence,
features/limits, manual entry and review history. Terminplan reuses the same selection
and displays a bounded daily/weekly axis. A human-confirmed day is a milestone;
appearance uncertainty is hatched; an unknown lower bound is an open point, and an
unknown date remains unresolved. Only supplied manual activity bounds form duration
bars. Soll explicitly remains unavailable. No overall completion percentage exists.
Language/theme changes preserve scope, event/date/filter and comparison intent.

See [operator guide](../user-guide/construction-events.md),
[research direction](../research/construction-information.md) and
[delivery review](../planning/construction-events-review.md).


Verification includes a real loopback-HTTP React/jsdom test: generated images run
through detector/persistence/API, the UI renders evidence, and a review persists a
milestone while retaining the original interval. This is executed DOM/HTTP evidence,
not execution of Chromium or independent real-data detector validation.
