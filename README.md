# Baufortschritt

Local construction-camera analysis for evidence-linked construction observations,
a construction event diary and a daily observed timeline. The long-term objective
is a camera-based **Ist-Terminplan**, compared with a future Primavera P6
**Soll-Terminplan**. Images establish visible observations and uncertainty; they do
not independently certify installation, technical completion or overall progress.

## Project overview

The project investigates useful information from one stationary construction camera.
Classical image processing comes first; no model training, fine-tuning, GPU, cloud
AI or external image-processing service is required. The first detector measures
configured red tower-crane mast visibility. Other detectors require separate research
and evaluation. CPU-first local operation targets ordinary workstations around
16 GB RAM; no hardware throughput or memory guarantee has been established.

## Current development status

**Implemented:** reusable ingestion/timestamp engines and an existing-image archive →
crane observations → temporal candidates → daily summaries → local persistence →
FastAPI → Bautagebuch/daily Ist-Gantt vertical slice, exercised with synthetic data.
Local Docker Compose runs the same application with persistent demo results and
operator reviews; it does not establish production authorization or detector accuracy.

**Experimental:** camera-specific HSV crane classification, visibility checks,
negative evidence and persistence parameters. Automatic events always require review.
User-reported camera experiments guide methodology; independent general accuracy
and certified construction-schedule equivalence have not been established.

**Planned:** additional detectors, stronger independent evaluation, image comparison
retrieval/registration, production authorization/storage/operations, optional approved
local pretrained models if needed, IFC assistance and Primavera Soll–Ist integration.

**Known verification gaps:** browser execution (workspace Chromium unavailable),
Windows operation, independent company-data usefulness/accuracy and production
security/recovery remain unverified. Component/live-HTTP React tests and HTTP smoke are separate
from browser execution. This is not a production-ready anonymous network service.

## Features

- Source inventory: authorized roots, separate registration/content identities,
  streaming fingerprints, profile binding and bounded header-only ffprobe metadata.
- Sequential optional PyAV ingestion preserving every emitted RGB frame, rational
  PTS/time base, presentation ordinal, integrity, cancellation and partial accounting.
- Configurable local timestamp recognition with original OCR evidence/conflicts,
  and review-first calendar/identity/cadence/timezone/DST validation and human history.
  Correlated Tesseract agreement is not independent verification. OCR is optional
  supporting infrastructure, not a prerequisite for construction analysis.
- Existing PNG/JPEG archives and frame-index CSV, or independently dated subsets;
  reviewed operational dates, optional hour/exact timestamp, unresolved dates and
  source provenance remain distinct. PTS never supplies capture dates.
- Actual configurable normalized-ROI HSV crane-mast detection, red density,
  vertical band support and visibility indicators; PRESENT/ABSENT/UNKNOWN evidence.
- Conservative first-visible candidates with appearance intervals, independent
  capture support, repeated-frame handling, explicit gaps and uncertain boundaries.
- Daily observation aggregation preserving conflicts, unprocessed/unknown images
  and missing days only within an explicitly configured expected range.
- Sequential daily/weekly/all analysis, targeted date refinement, content/configuration
  caches, measured work counters and safe persistent local snapshots/audit revisions.
- Scoped event API, registered image evidence, manual observations and explicit
  verification/correction/rejection without replacing the original automatic evidence.
- Bautagebuch with date/type/status filters, daily list, evidence/details/history;
  daily Ist-Gantt with reviewed milestones, uncertainty intervals, optional explicit
  manual activity spans and an honest unavailable Soll state.
- German (default), English and Turkish; Light (default), Dark and System themes,
  compact theme control and persisted language/appearance preferences.
- Existing Bildvergleich selection scaffold preserved. Its image retrieval, verified
  availability, zoom and slider remain planned; event evidence is a separate workflow.
- Digest-pinned backend/static frontend containers, native FFmpeg/Tesseract, health
  checks, persistent state and a loopback-only Compose entry point.

## Architecture

```mermaid
flowchart LR
    A[Existing image archive + reviewed dates] --> B[Python engine: detector observations]
    B --> C[Temporal candidates + daily summaries]
    C --> D[Local JSON results + append-only reviews]
    D --> E[FastAPI: scoped loopback REST + evidence]
    E --> F[React: Bautagebuch + daily Ist-Gantt]
    V[Optional video / timestamp supporting engines] -.-> A
    P[Future Primavera / IFC adapters] -.-> F
```

The framework-independent engine lives under `src/baufortschritt`; it imports no
FastAPI, React, SQLAlchemy or application code. The backend reads precomputed results;
it does not analyze images during page requests. The frontend receives registered
IDs, never filesystem roots. No PostgreSQL, Redis or broker is required. Optional
Compose places Nginx in front of an internal-only backend. The proposed dataset design remains
separate; existing master images are neither copied nor re-extracted.

## Repository structure

```text
src/baufortschritt/
  core/                  Profiles and identifiers
  ingestion/             Inventory and sequential decoding
  timestamps/            OCR evidence, validation and evaluation
  events/                Archives, crane detector, temporal/daily analysis, local store, CLI
backend/app/             FastAPI configuration, routes and services
backend/tests/           ASGI tests and local HTTP/browser-server helpers
backend/Dockerfile       Non-root Python/native runtime; backend/container.py initializes demo once
compose.yaml             Local-only application services and persistent state volume
compose.operator.example.yaml  Explicit operator bind-mount override template
frontend/src/            React pages, REST clients, shared locales and themes
frontend/tests/          Component tests and distinct browser specifications
configs/profiles/        Synthetic camera/OCR/validation examples
configs/events/          Synthetic detector and local-operator templates
tests/unit/              Engine invariants and failures
tests/integration/       Synthetic native/CLI and dependency-boundary checks
docs/                    Requirements, specifications, ADRs, research and user guides
```

Legacy local research originals are documented in
[legacy artifacts](docs/research/legacy-artifacts.md); private data and generated
outputs are deliberately outside the tracked repository structure.

## System requirements and installation

Non-Docker development requires Python 3.12+ and Node 22.12+. Docker bundles those
runtimes and needs a local Docker Engine/Compose installation (verified with Compose
v5.7.0). Development uses the existing `.venv` and
frontend dependencies on Linux. `pyproject.toml` is the package dependency contract;
`requirements-dev.lock` pins the reviewed Linux development closure. `frontend/package-lock.json`
records npm versions/integrity. The original local `requirements.txt` is a historical
research snapshot, not an alternative application install contract.

The base engine requires pinned `tzdata`. Optional extras: `events` (already used
NumPy, OpenCV Headless and Pillow), `video` (PyAV), `ocr` (NumPy/OpenCV Headless),
`backend`, `backend-test`, `test`. Native FFmpeg/ffprobe and Tesseract/English language
data are needed for their native integration cases; crane analysis needs neither
OCR nor original video. Never install a second OpenCV variant alongside Headless.

No dependency acquisition is required when the supplied environment is present.
For a new approved environment, follow the exact project-local provisioning commands
in [development workflow](docs/planning/development-workflow.md). Registry access
needs explicit approval; do not install system packages or automatically download
browsers/models. Windows needs its own environment and independent validation.

## Docker quick start

After approving public image/package acquisition, from the repository root:

```bash
docker compose up --build -d
docker compose ps
docker compose logs --tail=50
docker compose down
```

Open **http://127.0.0.1:5173** while the services are running. Select Beispielprojekt A /
Beispielkamera 1, then **Bautagebuch** or **Terminplan** for the actual synthetic
crane event, image evidence and daily Ist-Gantt. The existing DE/EN/TR and themes apply.
Nginx serves the compiled application and proxies `/api`; the backend has no host port.

The named `baufortschritt_application-state` volume preserves generated synthetic
images, results, feature cache and append-only reviews across restart/recreation and
`docker compose down`. Startup generates the existing demo only once. Incomplete or
corrupt state fails explicitly; it is not overwritten. Avoid `down --volumes` and
volume pruning when preserving results. Rebuild/update with `docker compose up --build -d`.

For private read-only source mounts, separate writable results, Fedora/Fish setup,
permissions/SELinux, subnet conflicts, backup/recovery and troubleshooting, follow the
[Docker operator guide](docs/user-guide/docker.md). Private data is never a build input.
Containers remain a local single-operator workflow without authentication/TLS;
company-approved multi-user production deployment remains outside this feature.

## Quick start — Fedora/Fish

From the repository root, create a **new** synthetic demonstration directory:

```fish
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli demo \
  --output .build-tmp/crane-demo
```

Start the backend:

```fish
env PYTHONPATH="$PWD/src" \
  BAUFORTSCHRITT_LOCAL_CONFIG="$PWD/.build-tmp/crane-demo/operator.local.toml" \
  .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, from the repository root:

```fish
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173`, select Beispielprojekt A / Beispielkamera 1 and open
**Bautagebuch**. Select the generated crane-mast candidate to inspect image evidence.
Open **Terminplan** for the daily uncertainty interval. Supply a reviewer reference,
reason and explicit day to verify an event; its original interval remains in history.
Reopening pages/restarting services reads results without recalculation. Existing
output directories are never overwritten; choose a fresh name to repeat the demo.

## Local analysis and configuration

The [executable operator guide](docs/user-guide/construction-events.md) covers existing
archives, date adoption, private configuration, analysis, diagnostics, manual review
and cache reuse. It uses Fish prompts and `micro`; no source-code changes are needed.
The [Docker guide](docs/user-guide/docker.md) runs that same analysis CLI in the backend image.

- `frame_index.csv`: `frame_id,filename,pts,time_base_num,time_base_den,pts_seconds,width,height`.
- Operational dates: `image_ref,date,review_reference`, with optional hour, reliable
  exact offset timestamp, capture group, reviewed visibility and declared source order.
- Generic `sample_id,file,date,hour,weekday,capture_slot` can be explicitly adopted
  into a separate operational mapping. Evaluation labels never automatically become
  production verification; OCR remains independent and optional.
- Copy synthetic templates to ignored `configs/events/*.local.toml`; configure a
  camera-specific normalized ROI, HSV/feature/visibility parameters and authorized
  roots/results. Camera OCR profiles remain versioned independently.
- Default daily analysis, optional weekly first pass and `all` date-interval refinement
  share content/configuration-aware caches. Sparse analysis may miss short events.
- Day-only observations need no hour. Reliable minutes/seconds are retained when
  supplied, not discarded or fabricated. Configured camera zones preserve DST uncertainty.

The backend configuration is opt-in via `BAUFORTSCHRITT_LOCAL_CONFIG`, not browser
paths or automatic `.env` loading. Private operation requires deliberate local
acknowledgment and `synthetic=false`; default operation remains synthetic. API paths
and local result schema are documented in the [event specification](docs/architecture/construction-events.md).

## Development and testing

From the repository root:

```fish
.venv/bin/python -m pytest
.venv/bin/python backend/tests/smoke_local.py
```

From `frontend/`:

```fish
npm test
npm run typecheck
npm run build
env PLAYWRIGHT_BROWSERS_PATH="$PWD/../.playwright-browsers" npm run test:e2e
```

Browser tests require an already provisioned approved executable; none is downloaded
by these commands. Discovery (`-- --list`) is not browser execution. Component tests
render actual synthetic engine output; a live-HTTP jsdom test verifies the full
detector → persisted result → API → React → reviewed milestone flow. HTTP smoke
independently exercises local backend/Vite transport, evidence and persistence. Generated test files stay inside
ignored workspace scratch. Packaging is checked offline with a built/installed wheel;
see the [delivery receipt](docs/planning/construction-events-review.md) for exact executed
commands, counts, failures, environment restrictions and final audit results.

Use small Conventional Commits, explicitly reviewed paths and requirement IDs.
Start coherent features from verified main, review/test them, then integrate with
`git merge --no-ff` and a meaningful `merge: integrate ...` message. Do not fast-forward
or squash meaningful feature histories. Start each subsequent feature from the new
main merge commit, never an old feature tip. Do not rewrite ordinary development history.
Verify merged main before safely
deleting an inactive feature branch. Safe fast-forward reference updates to an already
verified integration graph are a separate operation. No push is performed automatically.
See the [Git workflow](docs/planning/development-workflow.md#feature-integration-convention)
and [feature-branch history reconstruction](docs/planning/merge-topology.md).

## Data protection and security

Processing is local; no cloud AI, telemetry exporter, external storage or remote
image-processing service is configured. Development/tests use only synthetic data.
Private profiles/media/labels/results, dependency caches and generated diagnostics
must not be tracked. Ignore rules complement review; they are not a confidentiality
or access-control guarantee.

Local event access requires configured project/camera/source/archive roots and
registered image IDs with integrity checks. Host/peer/Origin checks and explicit
write headers limit loopback operation. Do not expose either service on a LAN,
external reverse proxy or tunnel. Compose explicitly trusts one internal Nginx peer;
all host publication stays on loopback. There is no authenticated reviewer identity, enterprise
project authorization, retention enforcement or certified backup/recovery. Real
multi-user deployment must wait for company-approved security and operations.
No claim of complete security, GDPR compliance or production readiness is made.

## Limitations

One camera sees only visible surfaces. Weather, illumination, occlusion, similar red
objects and camera movement can invalidate the configured mast signal. Brightness
alone does not establish visibility; negative color evidence needs explicit reviewed
visibility and still remains provisional. UNKNOWN is never absence.

A first-visible mast is not parts delivery, installation start/completion,
commissioning, operation or removal. Appearance intervals are not activity durations.
Only explicit manual activity bounds create activity bars. No overall completion
percentage, metric excavation volume or certified schedule is inferred. Detector
accuracy and independent company-data utility remain unestablished. Current local
JSON storage has documented bounds and single-operator recovery limits.

## Roadmap

1. Prepare construction-camera images and reliable available date mappings.
2. Research visual observability and classical features on development samples.
3. Evaluate the current crane observation/event diary/daily Ist slice independently.
4. Investigate excavation/ground states, foundation/slabs, material stock, walls/
   columns and storey visibility, implementing only methods supported by evidence.
5. Consider small approved CPU pretrained local models only if classical methods fail.
6. Add IFC assistance where useful, then Primavera P6 and evidence-linked Soll–Ist.

See the [roadmap](docs/planning/roadmap.md) and
[research direction](docs/research/construction-information.md). These are directions,
not implemented detectors or permission to start another feature.

## Documentation

- [Functional requirements](docs/requirements/functional.md), [frontend](docs/requirements/frontend.md), [non-functional](docs/requirements/non-functional.md)
- [System architecture](docs/architecture/system.md), [construction events](docs/architecture/construction-events.md), [camera profiles](docs/architecture/camera-profiles.md)
- [Source inventory](docs/architecture/source-inventory.md), [video ingestion](docs/architecture/video-ingestion.md)
- [Timestamp recognition](docs/architecture/timestamp-recognition.md), [timestamp validation](docs/architecture/timestamp-validation.md), [OCR evaluation guide](docs/user-guide/ocr-validation.md)
- [Proposed dataset storage](docs/architecture/dataset-storage.md), [ADRs](docs/decisions/README.md)
- [Construction operator guide](docs/user-guide/construction-events.md), [German help plan](docs/user-guide/README.md)
- [Docker operation and verification](docs/user-guide/docker.md)
- [Workflow](docs/planning/development-workflow.md), [delivery and pre-push review](docs/planning/construction-events-review.md), [changelog](CHANGELOG.md)

## License and ownership

No distribution license has been approved in this repository. No open-source license
is granted or added by this implementation. Ownership, publication destination and
any public distribution require the user's and company's approval. Successful tests
and a clean Git status do not authorize publication.
