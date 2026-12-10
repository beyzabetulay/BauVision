# Baufortschritt

Company construction progress analysis application for construction managers,
project managers and employees. The design supports future projects, cameras and
input sources. The next product milestone is a reusable video/image-archive to
validated image-dataset pipeline.

## Implemented foundation

- Framework-independent Python engine with validated, immutable camera profiles.
- Source inventory with independent registration/content identities, authorized
  local-file references, streaming SHA-256, profile fingerprints and header-only
  ffprobe metadata. Archives are hash-only; no archive members are inspected.
- Sequential video decoding through optional PyAV, with owned RGB24 frames, exact
  media PTS/time bases, source/stream/frame provenance, progress/cancellation and
  explicit partial failures. Opt-in selected diagnostic PNGs are not a dataset.
- Configurable local timestamp recognition from schema-2 profiles: independent
  date/hour/optional weekday candidates, bounded crop preprocessing/Tesseract TSV,
  raw evidence, conflicts, progress/cancellation and a user-operated evaluation CLI.
  Candidates are unverified; no capture timestamps or missing precision are fabricated.
- Framework-independent timestamp validation with versioned review-first policy,
  calendar/cadence/source checks, bounded explicit-order sequence checks, IANA/DST
  ambiguity, immutable manual review history and cancellable streaming integration.
  Optional experimental automatic acceptance is provisional, not verified ground truth.
- Portable IANA zone lookup, numeric timestamp-format grammar, Windows-reserved ID
  rejection, bounded TOML loading and dimension-only timestamp-region checks.
- Local FastAPI health API and explicitly synthetic catalog (two projects, two
  cameras per project). No filesystem discovery, imports, jobs or analysis results.
- React/TypeScript/Vite application with eleven navigable pages, reusable layout,
  synthetic project/camera selection and mandatory German/English/Turkish resources.
  German is the new-user default; locale-aware date/time/number formatting and
  persisted language preference preserve scope, page, date and hour selections.
- Reusable Light/Dark/System themes with Light as the new-user default, shared
  semantic tokens, a header quick toggle and synchronized Settings controls.
  System follows live OS/browser changes; preferences persist in localStorage.
  The compact header button uses local sun/moon icons and translated names/tooltips.
  Dark backgrounds use a neutral charcoal palette; Light retains the accepted design.
- Bildvergleich scaffold with two independent dates and hourly selectors, visible
  selections, noon defaults, selected-range information and two empty image panels.
  Dataset range and image availability remain explicitly unknown; no images are fetched.
- Dashboard placeholders for images, coverage, processing, construction progress and
  schedule deviation. All unavailable business functions are explicitly labeled.
- Synthetic Python/frontend tests, architecture, requirements and review records.

No independently verified real capture timestamps, permanent dataset generation, comparison/CV analysis, database, authentication,
authorization or deployment is implemented. The backend refuses production mode.
This scaffold is for local synthetic development only. Research remains separate;
pilot OCR results are preliminary, not production accuracy.

## Run locally

Use the existing project virtual environment and installed frontend dependencies.
No activation or automatic environment-file loading is required. From the repository
root, start the backend in one terminal:

```bash
PYTHONPATH=src .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, enter `frontend/` and run:

```bash
npm run dev
```

Open `http://127.0.0.1:5173`. Vite proxies `/api` to the loopback backend. The API
provides `/api/v1/health`, `/api/v1/demo/catalog` and `/api/v1/openapi.json`.
Interactive API docs/CDN assets are disabled. Navigation and planned pages work if
the API is unavailable; an explicit error/retry replaces synthetic selection.

Windows PowerShell backend command from the root (separate Windows environment):

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Run `npm run dev` from `frontend/` in a second terminal. Do not copy a Linux virtual
environment to Windows. Windows runtime validation remains outstanding.

## Verify offline

From the repository root:

```bash
.venv/bin/python -m pytest
```

From `frontend/`:

```bash
npm test
npm run typecheck
npm run build
npm run test:e2e -- --list
```

Root pytest includes engine and backend ASGI tests; `pytest tests` selects only the
engine suite. Test files remain under ignored `.pytest_tmp/`. Playwright discovery
is not browser execution. Browser binaries are not provisioned by this task; running
`npm run test:e2e` requires a separately approved local browser installation. See the
[completion review](docs/planning/foundation-completion-review.md) for exact evidence.
The newer [UI refinement review](docs/planning/ui-refinement-review.md) separates
user-supplied manual baseline acceptance from current automated checks. No browser
execution or manual acceptance of the new controls is inferred from that feedback.

## Dependencies and provisioning

Python 3.12+ and Node 22.12+ are required. `pyproject.toml` defines the engine and
optional application/test extras. The engine runtime depends only on pinned `tzdata`;
FastAPI/ORM/application modules never become engine dependencies. The engine wheel
contains only `baufortschritt`; run the backend from repository source.

`requirements-dev.lock` pins the Python development dependency closure tested on
Linux; it is not a cross-platform, hash-verified production lock. The unchanged
`requirements.txt` is an existing research snapshot and is not the application
installation contract. Frontend versions and integrity hashes are recorded in
`frontend/package-lock.json`. Repository-local npm configuration disables lifecycle
scripts, audit, funding and update notifications.

Registry access requires explicit approval. Earlier foundation provisioning was
approved; this UI refinement adds no dependencies and uses no registry or translation
service. No system packages or browser binaries were installed.
For separately approved future provisioning, see the
[development workflow](docs/planning/development-workflow.md). Runtime HTTP stays
on loopback; external storage, telemetry exporters, CDNs and cloud processing are
not configured.

## Documents and structure

| Document | Purpose |
| --- | --- |
| [Functional requirements](docs/requirements/functional.md) | Stable IDs, measurable criteria and delivery stages |
| [Non-functional requirements](docs/requirements/non-functional.md) | Confidentiality, deployment, access control and operational gates |
| [Frontend requirements](docs/requirements/frontend.md) | Scaffold acceptance and future calendar-based Bildvergleich |
| [System architecture](docs/architecture/system.md) | Dependency direction, settings and future jobs |
| [Dataset/storage](docs/architecture/dataset-storage.md) | Provenance, precision, collisions, DST and immutable publication |
| [Source inventory](docs/architecture/source-inventory.md) | Registration identity, duplicates, metadata, mutation policy and native boundaries |
| [Video ingestion](docs/architecture/video-ingestion.md) | Sequential decoder, frame/provenance, resources, cancellation and diagnostics |
| [Camera profiles](docs/architecture/camera-profiles.md) | Schema compatibility, configurable regions/strategies and limits |
| [Timestamp recognition](docs/architecture/timestamp-recognition.md) | Unverified OCR evidence and native/strategy contracts |
| [Independent OCR validation](docs/user-guide/ocr-validation.md) | Exact user-operated local commands, CSV and metrics |
| [ADRs](docs/decisions/README.md) | Nine decisions, approval status and documented amendments |
| [Roadmap](docs/planning/roadmap.md) | Dataset pipeline priority and release gates |
| [Workflow](docs/planning/development-workflow.md) | Local commands, provisioning, testing and reviewed Git commits |
| [Research](docs/research/ocr-experiments.md) | Supplied pilot evidence and independent validation needs |
| [Completion review](docs/planning/foundation-completion-review.md) | Severity-classified findings, evidence and remaining limits |
| [UI refinement](docs/planning/ui-refinement-review.md) | Three-language preferences, themes, comparison controls and acceptance provenance |
| [Foundation closure](docs/planning/foundation-closure.md) | Final polish, verified merge gates and non-blocking validation limits |
| [Source inventory delivery](docs/planning/source-inventory-review.md) | Actual foundation merge/base, synthetic tests and feature delivery evidence |
| [Inventory closure](docs/planning/source-inventory-closure.md) | Independently rerun source-inventory merge gates |
| [Video ingestion delivery](docs/planning/video-ingestion-review.md) | Source merge/base receipt, native decoding evidence and limitations |
| [Recognition delivery](docs/planning/timestamp-recognition-review.md) | Video closure/base receipt, synthetic OCR evidence and current limitations |
| [Historical review](docs/planning/foundation-review.md) | Previous task snapshot before Git delivery became authorized |
| [German help plan](docs/user-guide/README.md) | Planned employee-facing documentation |

```text
frontend/              Local React shell, DE/EN/TR, semantic themes and frontend tests
backend/               FastAPI application settings, REST schemas/services and tests
src/baufortschritt/     Independent configuration, ingestion, OCR evidence and validation
configs/profiles/      Synthetic camera profile; local profiles are ignored
tests/                 Engine unit/integration tests and synthetic fixture guidance
docs/                  Requirements, architecture, decisions, roadmap and reviews
experiments/           Preserved research, not production imports or committed data
reports/, results/     Existing ignored output directories
```

## Security and development boundaries

Use synthetic fixtures only. Do not inspect company media, BIM models, schedules or
private information. Never commit secrets, original inputs or generated analysis
outputs. No external processing/services or telemetry are authorized. Real deployment
requires company IT approval, authentication, project authorization and recovery
validation. Hosting, identity provider, storage and retention remain open decisions.

Follow [AGENTS.md](AGENTS.md). Retained foundation reference: `chore/project-foundation`.
The foundation reached main at `d27f11f`; source inventory was subsequently
fast-forwarded to main at `06fb305`. Both completed branches are retained.
Video ingestion was subsequently reviewed, corrected and fast-forwarded to main
`0e314cb`; its completed branch is retained. Recognition closure then reached main
at `f2294bb`. Current review branch: `feat/timestamp-validation`, created from that
updated main. Do not merge validation, push or start dataset storage without approval.

Language and appearance preferences survive reloads. Project/camera/date/hour intent
is retained while navigating or switching preferences in the current session, not
persisted across reloads. Native calendar popup presentation follows browser/OS
capabilities; formatted selected values use the chosen application language.
Native placeholders such as `mm/dd/yyyy` cannot be forced by an HTML date input's
language hint. Visible summaries use day/month/year order in German/Turkish and
the configured `en-US` month/day/year convention in English, with no timezone shift.

## Use the inventory engine

The public Python entry points are `SourceInventory`, `AuthorizedLocalSource`,
`FfprobeInspector`/`FfprobeConfig` and `fingerprint_file` under
`baufortschritt.ingestion`. Supply a validated CameraProfile and explicitly authorized
project/camera/root association; there is no CLI or upload endpoint yet.

Video inspection needs an approved local ffprobe executable (configurable name/path
and timeout). No native-tool package is installed automatically. Missing values stay
unknown; rates use Fraction and durations Decimal. Container-declared frame counts
are never estimated or decoding-verified. Header-only inspection may leave dimensions
unknown, including zero dimension sentinels. Source bytes are hashed before/after
inspection and observable changes abort registration. The in-memory registry is not
a persistent store, authorization layer, filesystem snapshot or native sandbox.

Native integration tests generate tiny synthetic MP4/WebM files under ignored
`.pytest_tmp/` when FFmpeg/ffprobe are already installed. No generated media is tracked.
The HTTP smoke now reserves fresh loopback ports; normal development remains on
8000/5173, with optional validated `BAUFORTSCHRITT_API_PORT` for the local Vite proxy.

## Use sequential decoding

`VideoIngestor.run(authorized_source, registration, consume_frame, ...)` delivers
every decoded frame synchronously with a one-based ordinal and immutable packed
RGB24 bytes. Use CancellationToken and on_progress callbacks without an application
framework. Check the returned completed/cancelled/failed state before accepting
provisional consumer side effects. PTS is media presentation time, never camera time.

The optional `video` extra pins PyAV 16.0.1; base imports/inventory do not require
it. The user approved its local binary-wheel provisioning for this task. No NumPy,
GPU, additional system package or automatic download is needed at runtime.
The native adapter preserves coded orientation and optional display-transform hints.
Unknown totals stay unknown; EOF without a declared count warns that coverage is
unverified. Limits are cooperative and do not establish a native sandbox or hard
process RAM quota. See the specification for integrity, retry and diagnostic contracts.

## Use timestamp evidence and independent evaluation

`TimestampRecognizer.recognize(decoded_frame, schema2_profile)` returns independent
unverified field evidence. RecognitionConsumer streams it into a caller-owned sink;
its structured failures/cancellation remain explicit. The optional `ocr` extra pins
already-installed NumPy/OpenCV Headless; no registry/system installation was performed.
Local Tesseract/language data are separate approved prerequisites, never downloaded
automatically. Schema-1 profiles still work for inventory/decoding without OCR.

The first recognition precision is hour only, with date and optional weekday evidence.
Whole-hour capture cadences such as 60 or 120 minutes are configurable; finer/misaligned
cadences explicitly fail. Date/hour candidates never become exact capture instants.
TSV confidence and agreement between PSM 8/13 are not independent verification.

For a local synthetic or separately user-authorized image corpus:

```bash
PYTHONPATH=src .venv/bin/python -m baufortschritt.timestamps.benchmark \
  --input-root <authorized-image-directory> \
  --profile configs/profiles/camera.local.toml \
  --ground-truth <independently-labeled.csv> \
  --output <new-local-report-directory> --exhaustive
```

Replace placeholders yourself; they are not shell-ready literal paths. Follow the
[independent validation guide](docs/user-guide/ocr-validation.md) for executable
private-path prompts and exact CSV/metric interpretation. Ground truth only scores
already generated candidates and optional validation decisions. Recognition-only
runs report recovery; opt-in policy runs add separate acceptance/error/review counts. The coding
agent does not need, and must not receive, private inputs or labels.

## Timestamp validation

Recognition closure was reviewed and locally fast-forwarded into main at `f2294bb`
from `0e314cb`; the recognition branch remains available. Validation is developed
separately on `feat/timestamp-validation` from that exact base and is not merged.

```python
from baufortschritt.timestamps.validation import (
    ExpectedSource, TimestampValidator, load_validation_policy,
)
policy = load_validation_policy(policy_path)
validator = TimestampValidator(profile, policy, ExpectedSource.from_registration(registration))
decision = validator.validate(recognition_evidence)
```

The committed [synthetic policy](configs/profiles/synthetic-validation.toml) defaults
to review. [Validation architecture](docs/architecture/timestamp-validation.md) defines
states, reason codes, provisional policy limits, chronology, slots and manual actions.
The [Fedora/Fish evaluation guide](docs/user-guide/ocr-validation.md) provides exact
local commands and separate OCR-recovery/policy/event metrics. Ground truth never
enters runtime decisions. See [delivery evidence](docs/planning/timestamp-validation-review.md)
for current executed checks and limitations. The next suggested branch is
`feat/dataset-storage`, requiring separate authorization; no storage feature is started.
