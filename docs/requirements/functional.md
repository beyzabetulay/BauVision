# Functional requirements

These are product requirements, not claims of implemented behavior. IDs are stable;
never reuse a retired ID. Acceptance criteria are release gates verified using
synthetic fixtures before approved company validation. Stages: F = foundation,
D = dataset pipeline, A = application, C = comparison, V = visual analysis,
I = BIM/schedule integration, E = construction events. FR-PRJ-003/004 and FR-APP-001/005 have partial
foundation implementations; FE-SCF IDs describe the local shell's narrower scope.
Frontend details use additional FE IDs in [frontend.md](frontend.md).

## Project and camera management

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-PRJ-001 | A | Maintain multiple projects. Create two synthetic projects, import data into each, and verify listing, reports and image retrieval never mix their records. |
| FR-PRJ-002 | D/A | Maintain multiple cameras per project. Import two cameras with identical capture slots; both remain independently addressable under the same project. |
| FR-PRJ-003 | F/D | Version camera profiles with project/camera IDs, date/hour regions, formats, interval and zone. Reject unknown schema versions, missing/unknown keys, unsafe IDs and invalid numeric ranges before processing; preserve a profile snapshot/hash per run. Foundation tests cover construction/structure, IANA zone/format configuration and supplied ROI dimensions; run snapshots and actual capture validation remain D work. |
| FR-PRJ-004 | D | Validate configured timestamp formats, ROI bounds and IANA zone; do not use host-local time. Synthetic invalid formats, unknown zones and out-of-image regions produce explicit configuration errors before extraction. |
| FR-PRJ-005 | D/A | Configure expected capture cadence, active date range, operating windows and time zone per camera. Two different schedules produce independently correct expected-slot reports; periods outside the configured observation window are not reported as missing. |

## Ingestion and timestamps

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-ING-001 | D | Accept local WebM and MP4 through replaceable adapters. Synthetic videos in both formats produce source inventory, decoder/tool versions and frame accounting; unsupported/corrupt input produces a classified error. |
| FR-ING-002 | D | Accept existing image archives as an alternative. A synthetic directory and a supported archive format produce the same logical frame records as equivalent images from video. Declare supported archive formats; reject unsafe members before writing. |
| FR-ING-003 | D | Enumerate every decodable frame; no fixed-rate sampling that can discard source captures. Every decoded frame receives a manifest record/disposition. Synthetic variable-duration and short-lived distinct captures are represented, reviewed or explicitly excluded with reasons. Decoder errors and unknown coverage are reported; they never imply complete source capture recovery. |
| FR-ING-004 | D | Recognize date and hour independently with configured evidence rules. Correct synthetic date/hour regions yield candidates with raw OCR evidence and method versions; hour-only evidence remains undated until independently supported. |
| FR-ING-005 | D | Validate candidates for calendar validity, 0–23 hour range, configured format/zone, source ordering and evidence conflicts. Invalid dates, impossible hours and contradictions enter review; no invalid candidate is promoted automatically. Confidence alone is insufficient. |
| FR-ING-006 | D | Detect byte-identical inputs, repeated encoded/decoded frames and capture-slot collisions separately. Exact duplicates retain all provenance references. Identical pixels at different verified times remain separate capture records. No similarity-based deletion of genuine captures. |
| FR-ING-007 | D | Detect missing expected intervals. A fixture with known gaps reports exactly those slots, with observation window/profile evidence; undecided timestamps are identified separately and do not count as verified coverage. |
| FR-ING-008 | D | Preserve originals and provenance. Source hashes are unchanged after success, failure and cancellation; each derived frame points to a source ID, frame/member locator, run and tool/configuration versions. |
| FR-ING-009 | D/A | Keep ambiguous, conflicting and unreadable timestamps in a review queue. A reviewer can approve, correct or exclude a candidate with actor, reason, previous value and time; history remains append-only and review items cannot vanish silently. |
| FR-ING-010 | D | Never invent missing date, hour or finer precision. An hour-only fixture cannot produce an exact timestamp or inferred date from video PTS, file mtime, neighboring records or today's date. Explicit manual resolution records its evidence and actor. |
| FR-ING-011 | D/A | Report progress, errors and cooperative cancellation. Every enumerated item has a terminal or resumable disposition; cancellation leaves no published partial dataset, preserves originals and reports a cancelled state distinct from failure. |

## Source inventory milestone

These are implemented metadata-only contracts. FR-ING-001/002/003 remain partial:
source inventory does not enumerate decoded frames or archive members.

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-INV-001 | D1 | Validate independent SourceId, project/camera/profile association and content identity. Tests prove unchanged registrations reuse IDs, conflicting explicit IDs cannot overwrite, equal bytes at different locations/cameras/projects remain independent, and duplicate references do not reveal another project's IDs. |
| FR-INV-002 | D1 | Stream SHA-256 through bounded reads, contain authorized local paths, reject nonregular/escaping sources and detect observable mutation using file observations plus pre/post-inspection hashes. Failure of an injected inspector yields no registration; successful inspection preserves original payloads. No persistent database or path-bearing public record. |
| FR-INV-003 | D1 | Inspect local video header JSON with an injected ffprobe boundary and no decoding heuristics/network protocols. Preserve rational rates, decimal durations and unknown fields; select a documented video stream and never estimate frame counts. Test missing tool/input/video, malformed/contradictory metadata, nonzero exit and timeout. Native synthetic MP4/WebM tests execute only with already-installed tools. |

## Sequential video ingestion milestone

FR-ING-001/003/008/011 have partial engine evidence below. Permanent manifests,
application jobs, OCR and complete capture-recovery claims remain outside this milestone.

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-VID-001 | D1b | Emit validated immutable RGB24 frames with independent source registration/content/project/camera/stream provenance, unique one-based presentation ordinals and exact optional integer PTS/Fraction time bases. Distinguishable synthetic pixels and independent metadata verify same-frame correspondence, including delayed/repeated frames and negative/unknown timing. Camera capture times remain unknown. |
| FR-VID-002 | D1b | Decode the selected real video stream sequentially without sampling, FPS conversion, interpolation or dropping repeated frames. MP4/WebM CFR/VFR fixtures preserve expected counts/pixels/rational timing. Shared inventory selection, coded dimensions and display hints are verified; detected corruption, empty streams, count mismatch and native failures cannot return completed. Unknown EOF coverage is explicitly warned. |
| FR-VID-003 | D1b | Stream through a synchronous decoder-independent consumer with owned buffers, measured decoded/delivered counts, optional declared totals, exact relative position, elapsed time and warnings/errors. Token cancellation and consumer/progress exceptions release native/file/generator resources and return explicit partial outcomes. Native hard-interruption guarantees are not claimed. |
| FR-VID-004 | D1b | Match registration hash/file observations before decoding, compare path/descriptor observations during processing, and verify a completion hash. Changed/replaced/missing/unreadable files fail explicitly; no original payload changes. Bound reads, accepted packet/RGB bytes and cooperative elapsed time; synthetic tests verify streaming allocation rather than complete-video accumulation. Controlled-root/snapshot/native-quota limitations remain documented. |
| FR-VID-005 | D1b | Offer opt-in selected diagnostic PNG export to a new explicit directory, with ordinal filenames and a path-free provenance manifest. Tests verify pixels, timing/provenance, selection, byte budget, failure handling and refusal to overwrite directories/files. No capture-date filenames or permanent dataset publication. |

## Timestamp recognition evidence milestone

These implemented engine contracts are partial FR-ING-004/009 evidence. The separate
FR-VAL milestone below implements provisional cross-field/sequence/DST decisions;
independent reliability approval and dataset publication remain outstanding.

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-OCR-001 | D2a | Version configurable date/hour/optional weekday ROIs, numeric date format, zone/cadence/precision, preprocessing, whitelist/language/PSM and primary/fallback/diagnostic strategy limits. Keep schema-1 loading/hash compatibility. Reject unsupported precision/cadence and unknown/malformed settings. Tests cover two-hour cadence and reject 30/90-minute hourly recognition. |
| FR-OCR-002 | D2a | Extract exact bounded coded-image RGB24 regions, convert RGB-to-gray correctly and preprocess small immutable crops using raw/cubic/CLAHE/adaptive Gaussian/blackhat. Tests cover resolutions, positions, red-channel grayscale, invalid bounds/kernels/sizes and pixel caps without altering originals. |
| FR-OCR-003 | D2a | Execute local configurable Tesseract with binary memory input, bounded stdout/stderr draining, finite timeout, cancellation and sanitized errors. Preserve raw TSV/word text/confidence/version; native synthetic and injected failure tests distinguish missing executable/language, encoding, malformed output, empty, nonzero exit and timeout. Confidence is not calibrated correctness probability. |
| FR-OCR-004 | D2a | Preserve frame/profile/strategy/ROI/raw/normalized/parsed provenance and every conflict independently for date/hour/weekday. Strict two-digit hours reject ambiguous single digits; retain missing timing/precision. Always collect minimum evidence despite valid primary output; exhaustive mode is explicit. Metrics count attempts, candidates, empty/malformed/conflicting/failure/partial states, never unlabeled accuracy. Cancellation cannot produce ingestion success. |
| FR-OCR-005 | D2a | Provide user-operated local image/CSV evaluation with no ground-truth input to generation. Tests prove unchanged OCR calls/candidates under changed labels, correct per-method exact/valid-wrong counts, potential recovery, trusted slot grouping, unreadable-image denominators and exclusive output. Reports distinguish candidate recovery from absent automatic-selection accuracy; no private data is accessed by agents. |

## Timestamp validation milestone

Implemented development contracts, not production-accuracy or publication approval.
Persistent review queues, complete expected-slot coverage and storage remain future
FR-ING/FR-DAT work. Unit evidence is in `tests/unit/timestamps/validation`; integration
and isolated dependency evidence is in timestamp recognition/validation integration tests.

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-VAL-001 | D2 | Preserve typed source/fingerprint/project/camera/frame/stream/profile/evidence identities, candidate values, checks, policy digest/version, four states, selected/proposed values, ambiguity and immutable automatic/manual history. Evidence digests and selected-value invariants fail explicitly. |
| FR-VAL-002 | D2 | Check Gregorian/leap dates, 0–23 hours, inclusive optional capture-date range, whole-hour precision, configured civil cadence/anchor and optional independent weekday consistency. Invalid settings fail, missing evidence is never inferred; identity/recipe mismatches cannot be promoted. |
| FR-VAL-003 | D2 | Default plausible candidates to review. Preserve all conflicts and bounded combinations; explicit provisional consistency acceptance requires complete unique fields, independent weekday/date match, configured bounds/cadence and a unique feasible slot. Neither confidence nor correlated PSM agreement verifies correctness; tests preserve valid-wrong acceptance limits. |
| FR-VAL-004 | D2 | Use bounded per-source/stream context only under explicitly established chronology. Cover repeats, possible interval gaps, calendar transitions, backwards observations/ordinals, unknown/conflicting intermediates, multiple sources and context eviction. Temporal checks may challenge but never promote or generate timestamps. |
| FR-VAL-005 | D2 | Use pinned configured IANA rules; distinguish civil hour, slot identity, derived UTC slot boundary, ambiguous folds and nonexistent hours. Synthetic Europe/Berlin spring/autumn tests preserve both offsets and prohibit arbitrary fold choice. Unsupported mappings fail explicitly. |
| FR-VAL-006 | D2 | Expose review reason/candidates/conflicts/frame/proposal and explicit human approval/correction/rejection with reviewer, audit time, evidence and immutable linked history. Corrections stay separate from OCR; fold resolution requires independent human evidence. No persistent review screen/database. |
| FR-VAL-007 | D2 | Integrate sequential ingestion/recognition/validation with one-decision buffering, bounded context, cooperative cancellation, progress, EOF flushing, four disposition counters and explicit partial/failure accounting. Synthetic native integration preserves frames/PTS; failed sinks are not retried. Counts are not measured accuracy. |
| FR-VAL-008 | D2 | Score fixed policy decisions separately from OCR recovery only after runtime returns. Changed labels leave decisions/calls unchanged; event grouping prevents repeated-frame inflation, unreadable inputs remain in requested denominators and fold accuracy remains unknown. Document exact local Fedora/Fish evaluation with separate development/untouched sets. |

## Master dataset

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-DAT-001 | D | Store validated master images by project, camera and timestamp slot. An unambiguous hourly slot can use `2026-05-08_12-00.png`; the manifest explicitly states hourly precision. Exact timestamps, if available, retain seconds, offset and source precision separately. |
| FR-DAT-002 | D | Make names collision-safe. Two distinct images in one slot never overwrite each other; deterministic disambiguators and a collision status retain both. Content-hash collisions must be detected by integrity checking, not assumed impossible. |
| FR-DAT-003 | D | Handle DST ambiguity. Both occurrences of an autumn repeated local hour retain distinct offsets/folds; unresolved fold enters review. A spring nonexistent hour is not fabricated or treated as an expected missing capture. |
| FR-DAT-004 | D | Emit versioned frame manifests. Every enumerated frame has a unique ID, source locator, disposition, timestamp evidence, hashes and run/configuration identity; accounting totals reconcile exactly. Unknown decode coverage is recorded separately. |
| FR-DAT-005 | D/A | Emit missing-image and quality reports with verified, missing, review-pending, excluded and out-of-window states. Expected-slot totals reconcile with the declared schedule and distinguish processing failures from absent source evidence. |
| FR-DAT-006 | D | Support daily and ISO-week subsets using camera-local dates, explicit reference hour and immutable membership manifests. Creating both subsets adds no duplicate master image payloads. |
| FR-DAT-007 | D | Reproduce logical datasets. Identical inputs, tools, profiles and review decisions yield identical selected frame IDs, image hashes and normalized manifest digest; run IDs/wall-clock audit metadata are excluded from logical equality. |
| FR-DAT-008 | D | Reprocess safely. An identical completed run reuses a verified immutable dataset; changed tools/configuration/reviews create a new revision. Failed or cancelled runs never replace the active revision; concurrent same-slot writers cannot overwrite data. |
| FR-DAT-009 | D | Verify integrity. Missing or modified source/derived payloads fail hash verification and make the revision unavailable for publication until resolved. Never repair by silently substituting another capture. |

## Application and image comparison

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-APP-001 | A | Provide dashboard, project/camera selection, imports, jobs/errors, archive, review, comparison, reports/export, Soll–Ist Gantt and settings navigation. Each page has an accessible route or explicitly labeled future capability; no fabricated data or placeholder success. |
| FR-APP-002 | C | Bildvergleich has two independent calendar date controls and independent available-hour choices. Changing one side preserves the other selection; both retrieve actual authorized stored frame IDs. See FE-CMP-001–008. |
| FR-APP-003 | C | Show available, missing and unverified dates/hours with text and visual indicators. Default to 12:00. A missing noon capture shows an explicit absence and labeled alternatives requiring employee selection; never substitute silently. |
| FR-APP-004 | C/V | Provide side-by-side comparison, synchronized zoom and before/after slider; retain independent timestamps, offsets, verification state and provenance labels. Heatmaps arrive only after a validated V milestone and must identify algorithm/version and limitations. |
| FR-APP-005 | A | Default to German; German, English and Turkish are mandatory for all current and future user-facing features through centralized resources and locale-aware date/time/number formatting. All critical import, missing-data, review and permission messages render in all three languages without changing canonical metadata or selection intent. |
| FR-APP-006 | A | Export authorized reports and dataset/subset references with revision and provenance. A synthetic export contains only the requested project/camera and reports unresolved/missing slots; no hidden substitution or private filesystem paths. |

## Construction event slice

These requirements implement the clarified construction-information direction.
OCR/validation remain optional supporting evidence, not a prerequisite for daily analysis.

| ID | Stage | Requirement and acceptance criteria |
| --- | --- | --- |
| FR-EVT-001 | E | Framework-independent detector, observation and event contracts separate raw features, PRESENT/ABSENT/UNKNOWN, temporal inference and manual provenance. |
| FR-EVT-002 | E | Configured normalized ROI, two HSV red ranges, density/bands and brightness/contrast produce actual crane-mast evidence. Low signal alone is never reliable absence; synthetic tests exercise ROI/channel/threshold/visibility cases. |
| FR-EVT-003 | E | Existing frame-index archives and reviewed date subsets preserve identities, dimensions and rational media timing without inferring capture dates. Day-only, optional hour, exact offset timestamps and unresolved dates remain distinct; unsafe paths fail. |
| FR-EVT-004 | E | Appearance candidates preserve absent/positive/unknown evidence, interval uncertainty, capture independence and persistence. Duplicate image bytes/groups do not inflate support; no installation/completion/removal claim. |
| FR-EVT-005 | E | Daily counts retain conflicts, unprocessed and unresolved observations. Missing days require configured expected bounds; no fabricated hours or activity durations. |
| FR-EVT-006 | E | Sequential CPU analysis, daily/weekly/all interval selection, material-input cache identity, immutable exclusive snapshots and append-only reviews survive restarts. Report measured counts, failures, cancellation and duration. |
| FR-EVT-007 | E | Scoped local API and DE/EN/TR themed Bautagebuch/daily Ist-Gantt consume generated results, expose authorized evidence and manual review, preserve selection and show Soll unavailable. No browser paths or unauthenticated network private-data access. |
| FR-EVT-008 | E | Explicit manual records, verification, correction and rejection append reviewer/time/reason/revision history. Original automatic evidence remains reconstructible and never becomes a fake manual or automated result. |
| FR-EVT-009 | E | Reproducible small synthetic archive exercises real pixels → detector → temporal/daily → persistence → API → event log/Gantt. Record actual verification and distinguish component tests from browser execution. |

## Future construction analysis

| ID | Stage | Requirement and measurable acceptance criteria |
| --- | --- | --- |
| FR-ANA-001 | V | Assess image quality with recorded metrics/reasons. Synthetic blur, darkness and obstruction cases expose scores and configurable thresholds; held-out validation is required before automatic exclusion. |
| FR-ANA-002 | V | Register images and record transform, method and residual error. Known synthetic transforms meet an agreed numerical tolerance; failed registration blocks quantitative comparison. Tolerance must be approved before implementation acceptance. |
| FR-ANA-003 | V | Normalize illumination as a derived view. Preserve originals, parameters and transform order; synthetic illumination-only changes are evaluated separately from structural change using a documented validation set. |
| FR-ANA-004 | V | Version ROIs per camera with effective dates. A comparison identifies the exact ROI revision used; invalid/out-of-bounds geometry fails validation. |
| FR-ANA-005 | V | Produce change detection and temporal persistence evidence. Every output identifies input frames, mask/ROI, algorithm, parameters and uncertainty; agreed held-out metrics and thresholds are mandatory before claiming dependable detection. |
| FR-ANA-006 | V | Compare daily/weekly progress using explicit subset policies. Missing captures remain visible; a synthetic multi-day change is distinguished from a one-frame transient using a documented persistence rule. |
| FR-INT-001 | I | Link IFC/BIM elements to project/camera/analysis evidence with explicit coordinate and unit transforms. A synthetic model round-trips element IDs and transform versions; unsupported geometry is reported. |
| FR-INT-002 | I | Import approved Primavera P6 schedule exports through an adapter. A synthetic schedule preserves activity IDs, baseline revision, calendars, dependencies and date/time semantics; unsupported fields are reported without silent loss. |
| FR-INT-003 | I | Show Soll–Ist Gantt with linked schedule revisions and dated observational evidence. Planned, observed and unknown states are distinct; missing or uncertain evidence cannot automatically mark an activity complete. |
| FR-INT-004 | V/I | Quantitative progress/volume claims require independent evidence and validated geometry/calibration. A single-camera observation cannot be labeled a reliable metric excavation volume or complete project progress without a documented validation basis. |

## Traceability and completion

Future changes cite the relevant IDs in tests and review descriptions. Meeting the
foundation gate does not satisfy D/A/C/V/I/E acceptance. No accuracy or performance
threshold lacking an approved validation dataset is considered passed. Operational
and release gates are in [non-functional.md](non-functional.md); stage exit criteria
are in the [roadmap](../planning/roadmap.md).


Construction-event evidence is mapped in the [delivery review](../planning/construction-events-review.md).
FR-EVT has synthetic engine/API/component/HTTP evidence; blocked browser execution,
independent company evaluation and production gates remain explicit. This implements
partial FR-ANA/INT capabilities without claiming those broader release criteria.
