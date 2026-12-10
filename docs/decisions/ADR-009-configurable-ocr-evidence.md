# ADR-009: Configurable local OCR produces evidence, not verified timestamps

Status: **Proposed** — implemented development contract; production promotion,
independent validation, language data and native isolation require company review.
Date: 2026-12-04. Traceability: FR-OCR-001–005, FR-ING-004/005/009/010, ADR-006/007.

Use schema-2 camera profiles for independent date/hour/optional weekday regions,
ordered preprocessing/PSM/language/whitelist strategies and explicit processing limits.
Reuse immutable decoded RGB frames, identifiers, canonical profile references,
numeric format grammar, classified errors and cancellation contracts.

Use the already-installed OpenCV Headless/NumPy pair as one optional OCR extra;
do not install a second OpenCV variant. Native local Tesseract consumes in-memory
PNG and returns bounded TSV. An injected backend makes failures/provenance independently
testable. No image/cloud API, database or production framework dependency.

Collect at least two attempts despite plausible primary output; continue configured
fallbacks on errors/disagreement. Explicit exhaustive mode evaluates all configured
strategies within limits. Keep raw/normalized/parsed evidence separate, preserve all
distinct candidates and never use same-engine PSM agreement or confidence to verify.
The dark synthetic fixture demonstrates correlated valid-but-wrong recognition.

Provide a local benchmark whose ground truth only scores already-generated evidence.
Report per-method exact matches, false valid candidates and potential recovery,
separating per-frame and trusted manually grouped slot denominators. Recognition itself
implements no automatic selection policy. The separate ADR-010
validation layer adds an explicitly provisional policy with independent evaluation
metrics; no production accuracy claim is established.

Rejected: importing pilot scripts/annotations, hardcoded current-site ROIs, hour-only
results promoted to exact timestamps, executing every combination unconditionally,
cloud OCR and label-driven candidate repair. Independent multi-month/nighttime company
validation remains user-operated and outside agent data access.
