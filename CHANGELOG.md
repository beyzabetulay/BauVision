# Changelog

Changes follow Conventional Commits; Unreleased does not imply a deployed release.

## Unreleased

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
  main retains the exclusion baseline and foundation work is on a review branch.
- No production OCR/media/CV, database, authentication or deployment was implemented.
- Browser execution and Windows validation remain unverified; Playwright discovery
  alone is not a passing end-to-end test. See the completion review for evidence.
