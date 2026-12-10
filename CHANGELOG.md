# Changelog

Changes follow Conventional Commits; Unreleased does not imply a deployed release.

## Unreleased

### Timestamp validation

- Reviewed recognition and added a deterministic correlated wrong-hour regression;
  locally fast-forwarded main from `0e314cb` to `f2294bb`, retaining the branch.
- Added typed versioned validation decisions with original evidence/digests, four
  dispositions, calendar/range/cadence/weekday/source checks and conflict preservation.
- Added default review-only and explicitly experimental consistency acceptance;
  matching weekday does not independently verify the hour or establish ground truth.
- Added bounded explicitly ordered temporal context, repeats/possible gaps/unknowns,
  pinned IANA DST slot identities and explicit human corrections/history/fold evidence.
- Integrated sequential ingestion/recognition/validation, cooperative cancellation,
  one-decision finalization, progress and partial/failure accounting.
- Extended local benchmark with separate label-isolated policy and grouped event
  scoring; added Fedora/Fish instructions. No real company evaluation was accessed.
- Validation stays on `feat/timestamp-validation`; no permanent storage, API/UI,
  database, timestamp filling, production deployment or automatic accuracy claim.

### Configurable timestamp recognition

- Reviewed/corrected video-ingestion time budgets and fast-forwarded main from
  `06fb305` to `0e314cb`. Recognition was subsequently merged at `f2294bb` after closure review.
- Added backward-compatible schema-2 camera OCR profiles, preserved schema-1 digests,
  validated regions/recipes/limits and explicit hour-only cadence/precision support.
- Added immutable RGB ROI/grayscale handling, configurable cubic/CLAHE/adaptive/
  blackhat transforms and bounded local Tesseract stdin/TSV execution.
- Added independent unverified date/hour/weekday candidates, raw attempts/conflicts,
  engine/profile/frame provenance and streaming recognition metrics/cancellation.
- Added local ground-truth evaluation with per-method exact/valid-wrong counts,
  frame and explicitly labeled slot recovery, input errors and no truth-driven OCR.
- Reused installed NumPy/OpenCV Headless without downloads/duplicate OpenCV packages.
- Recorded synthetic native OCR evidence, including correlated valid-but-wrong PSM
  agreement under dark contrast; synthetic tests do not establish production accuracy.
- Recognition itself performs no timestamp verification; validation is a separate layer.
  No temporal correction, missing-time filling or dataset publication.

### Sequential video ingestion

- Review correction: separated the default decoder-time budget from synchronous
  consumer time; overall elapsed deadlines are opt-in and phase durations are reported.

- Independently reviewed source inventory and reran all merge gates; locally
  fast-forwarded main from `d27f11f` to `06fb305`, retaining the completed branch.
- Added optional pinned PyAV decoding behind framework-independent frame/session
  contracts, preserving RGB pixels and exact rational timing from the same frame.
- Preserved repeated frames, delayed B frames, VFR timing and coded orientation;
  stream selection now shares one policy with ffprobe.
- Added registration integrity checks, bounded streaming, cooperative cancellation,
  progress, explicit failure/partial accounting and decoder-library provenance.
- Added opt-in exclusive ordinal-based diagnostic PNGs and path-free manifests.
- Added synthetic pixel/timing/stream/rotation/truncation/resource/failure tests and
  ADR-008. No OCR, capture-time inference, permanent datasets or new API/UI feature.
- Video ingestion was merged at `0e314cb`; native hard resource isolation, browser and
  Windows validation remain outstanding.

### Source inventory

- Added framework-independent typed source/content/file/profile/provenance models,
  a shared identifier validator, bounded SHA-256 and read-only authorized roots.
- Added configurable header-only ffprobe JSON inspection with precise rational
  rates/decimal durations, unknown metadata and classified/sanitized failures.
- Added transactional in-memory registration, immutable conflict handling and
  project-scoped duplicate references; archives remain hash-only and uninspected.
- Added synthetic unit/failure tests, native MP4/WebM generation/probing and isolated
  dependency checks. No frame decoding/extraction or source-management endpoints.
- Corrected fixed-port smoke contamination by isolating its child servers on fresh
  loopback ports. Default employee development ports and UI remain unchanged.
- Initial source-inventory delivery followed foundation's local fast-forward from
  `207835e` to `d27f11f`; its subsequent merge is recorded above, not a production release.

### Final foundation polish

- Replaced visible theme-toggle text with local sun/moon SVGs, localized accessible
  names/tooltips and a compact 44-pixel square button; shared preferences are retained.
- Refined dark surfaces to neutral charcoal, preserving Light and the orange accent.
- Added per-input language hints and explicit DE/US-English/TR date formatting while
  retaining native calendar controls and ISO civil state. Browser placeholder format
  is not controlled by the application.
- Verified the foundation closure gates; user-authorized local fast-forward merge
  is recorded in the closure report. Production readiness remains a separate gate.

### UI refinement

- Added English to mandatory German/English/Turkish resources, translation parity,
  document language metadata and shared civil-date/hour/number formatting.
- Added persistent Light/Dark/System preferences, semantic light/dark palettes,
  System media-query updates and synchronized header/Settings controls. Preserved
  the accepted light layout and orange accent; added no dependencies or UI framework.
- Replaced the generic Bildvergleich placeholder with independent A/B calendar and
  hourly controls, noon defaults, selected-range text and empty image panels.
  Scope/date/hour selections survive preference changes; actual image retrieval
  and availability remain unavailable.
- Added preference, System behavior, selection-preservation, translation and token
  contrast tests; expanded the browser spec without claiming browser execution.
- Recorded user-supplied manual baseline feedback separately from automated evidence.

### Added

- Local FastAPI health/synthetic catalog scaffold and offline ASGI tests, with no
  upload/storage/processing endpoints and no production mode.
- React/TypeScript/Vite shell with eleven pages, synthetic project/camera selection,
  accessible navigation, honest unavailable states and responsive desktop layout.
- Central German/English/Turkish resources, persisted locale preference and state-preserving
  language switching; component/client tests and a Playwright integration spec.
- Reviewed Python development pins and npm integrity lock, with local-only caches.
- Requirements, architecture/storage design, seven ADRs, roadmap, research summary,
  persistent agent instructions and severity-classified foundation review.
- Minimal importable engine, synthetic profile, unit/integration infrastructure and
  demonstrated wheel building/import.

### Fixed

- Profile value construction now enforces the same invariants as TOML loading.
- Unknown/unsafe IANA zones, unsupported/duplicate numeric format directives and
  Windows-reserved IDs fail early. Profiles are bounded to 64 KiB.
- Timestamp rectangles can be checked against supplied image dimensions without
  media decoding. Removed an incidental test assumption that regions cannot overlap.
- Clarified normalized dataset digest exclusions to avoid revision-ID circularity.
- Updated stale documentation and agent rules for authorized scaffold/Git scope.
- Consolidated ignore rules without dropping existing data exclusions.

### Delivery and limitations

- The previous read-only Git blocker was resolved through approved local Git commands;
  main now contains verified foundation/inventory; video ingestion stays on its review branch.
- No production OCR/CV, database, authentication or deployment was implemented.
- Browser execution and Windows validation remain unverified; Playwright discovery
  alone is not a passing end-to-end test. See the completion review for evidence.
