# System architecture

## Scope and boundaries

Baufortschritt is a modular monolith for multiple projects, cameras, source types
and employees. This foundation supplies a validated engine configuration boundary,
a local synthetic FastAPI API and a React/TypeScript/Vite shell. The local processing
engine is implemented through timestamp validation; real data storage, authentication
and deployment remain future work.

```mermaid
flowchart TD
    Employee[Employee browser: React / TypeScript / Vite]
    API[FastAPI: authentication and project authorization]
    Services[Application services and job coordination]
    Engine[Framework-independent Python processing engine]
    Repositories[Repository adapters: SQLAlchemy / PostgreSQL]
    Files[Company-controlled filesystem storage]
    Tools[Local FFmpeg / Tesseract / OpenCV / scikit-image]
    Employee -->|REST| API
    API --> Services
    Services --> Engine
    Services --> Repositories
    Services --> Files
    Engine --> Tools
```

Arrows describe dependency/call direction. Storage and job execution are accessed
through explicit contracts at engine boundaries; the engine does not import
FastAPI, application services, ORM models or database-specific code. Repository
implementations stay in the application layer. React never invokes processing
tools directly or receives storage paths. Media access is authorized by the backend.

## Module responsibilities

| Area | Responsibility | Foundation state |
| --- | --- | --- |
| `src/baufortschritt/core` | Shared configuration, domain values/errors; later job/progress contracts | Validated profiles, portable IANA zone/format checks and dimension-only ROI checks |
| `ingestion` | Inventory, sequential decoding and frame accounting | Implemented header-only registration plus optional PyAV sequential frames, exact provenance, integrity, progress/cancellation and selected diagnostics; persistent manifests/jobs remain planned |
| `timestamps` | Configurable local OCR, independent candidates and evaluation | Implemented unverified date/hour/optional weekday evidence; timestamp selection/validation/promotion remain planned |
| `datasets` | Manifests, immutable publication, duplicate/gap reports and subsets | Planned |
| `vision` | Quality, registration, normalization and change primitives | Planned |
| `analysis` | Temporal/persistence and progress interpretation | Planned |
| `integrations` | IFC/BIM and schedule adapters | Planned |
| `backend/app/api` | REST transport; future authenticated identity and project policy | Local health and explicitly synthetic catalog routes |
| `backend/app/services` | Use-case coordination and transaction boundaries | Synthetic catalog use case only |
| `backend/app/schemas` | Transport models, separate from engine domain values | Health/demo catalog response contracts |
| `backend/app/models`, `repositories` | Persistence models and storage adapters | Planned |
| `backend/app/workers` | Job executor adapter, lifecycle and resource limits | Planned |
| `backend/tests` | Offline ASGI contract tests | Implemented; no database |
| `backend/migrations` | Alembic migrations | Planned |
| `frontend/src` | REST client, components, pages, hooks, layouts, locales, theme, types | Eleven-page shell, DE/EN/TR, Light/Dark/System and controlled comparison intent/empty image panels |
| `frontend/tests` | Vitest and Playwright acceptance checks | Component/client tests and one browser integration spec; see execution report for actual runs |
| `deployment` | Approved Docker Compose configuration and operational instructions | Planned |
| `experiments` | Research scripts and hypotheses, never runtime imports | Existing, preserved |

Create directories when actual code/tests need them. Avoid placeholder services,
duplicate model hierarchies and dozens of empty packages. The first adapter will
establish a narrow protocol based on the dataset/provenance specification.

## Foundation profile schema

The structural version-1 loader accepts exactly the fields in
`configs/profiles/synthetic-camera.toml`. `schema_version` must be integer 1.
Project/camera IDs match `[a-z0-9][a-z0-9_-]{0,63}` and exclude Windows reserved
device names (`con`, `prn`, `aux`, `nul`, `com1`–`com9`, `lpt1`–`lpt9`). Capture interval is an integer
from 1 through 1440 minutes and reference hour is an integer from 0 through 23;
booleans are rejected as integers. Format strings form a nonempty list, each 1–128
characters without control characters. Require `%Y`, `%m`, `%d`, `%H`; optionally
allow `%M`, `%S`, `%f`, `%z` and literal `%%`. Reject repeated/unknown directives,
two-digit years and locale/platform-specific directives. This defines configuration
grammar, not recognition or validation of an actual capture timestamp.
`timezone` must resolve in the declared bundled `tzdata` database; reject unsafe
path components and missing zones. Do not rely on host-local time or the OS TZPATH.
Date/hour regions each have exactly `x`, `y`, `width` and `height`: integer origins
0–100000 and positive dimensions 1–100000. These bounds define the preliminary
schema, not supported image resolutions. `validate_for_image(width, height)` checks
rectangle bounds with explicit dimensions; future ingestion must call it after
decoding. Overlap between date/hour regions is permitted. Files are UTF-8 TOML,
limited to 64 KiB before parsing. Direct value construction enforces the same
invariants. Actual timestamp/DST evidence, operating windows, storage containment
and upload handling remain future boundaries. The loader trusts the caller to
select an authorized profile path; it is not an upload endpoint.

## Target technology decisions

Python processes media using local FFmpeg, Tesseract, OpenCV and scikit-image.
FastAPI coordinates the engine; React/TypeScript/Vite forms the employee interface.
PostgreSQL stores application entities through SQLAlchemy; Alembic manages schema
migrations. pytest covers Python, Vitest/Playwright cover frontend workflows.
Docker Compose on approved company infrastructure is the deployment target.

The engine requires Python 3.12+, standard-library TOML parsing and pinned `tzdata`
for portable timezone validation. Application dependencies are optional engine
extras; the engine wheel contains only `baufortschritt`, not the backend. The backend
runs from repository source. `requirements-dev.lock` pins the reviewed Python
development dependency closure; the frontend has an npm integrity lock.
`requirements.txt` remains the unchanged research snapshot. Lock updates require
explicit registry approval; production artifact signing/hashes, native tool versions
and offline company provisioning remain future work. No Redis,
Celery, Kubernetes or microservice split is necessary for the current design.

## Local application scaffold

The backend exposes only `GET /api/v1/health`, `GET /api/v1/demo/catalog` and local
OpenAPI JSON. Interactive API docs are disabled to avoid CDN assets. The catalog
contains two explicitly synthetic projects with two cameras each; it returns no
media, progress metrics or filesystem paths. Application settings accept only
development/test and refuse production mode. Host validation and loopback launch
commands are development safeguards, not authentication.

The frontend uses same-origin REST through Vite's loopback proxy. Hash routes keep
all eleven pages navigable without production routing infrastructure. Project/camera
and comparison intent live above page components. Locale and theme providers never
key/remount the workspace by preference; changing either preserves project, camera,
date and hour selections. Locale and theme preferences persist in separate
localStorage keys with session-only notices if storage is blocked. Selection intent
remains in memory across routes and is not persisted on reload.

German (`de`, default), English (`en`) and Turkish (`tr`) have identical centralized
translation shapes and are mandatory for future features. Shared Intl formatters
handle dates, hours and numbers. Comparison dates are ISO civil strings and capture
hours are integers: a UTC formatting anchor prevents browser-zone date shifts and
does not establish capture evidence. The header's Today date is the current browser
date, distinct from selected camera dates and future real capture instants.

`ThemeProvider` owns Light/Dark/System preference and resolved light/dark state.
New users default to Light regardless of OS. System uses a media-query listener;
explicit Light/Dark stops following it. The header toggle selects the opposite
resolved theme explicitly, while Settings exposes all modes. The root `data-theme`
selects semantic CSS tokens and native `color-scheme`; components share one stylesheet.
Tokens include statuses, inputs, disabled states, tables and visualization roles.
No additional UI framework or external service is introduced.

`Comparison` is a controlled view over typed A/B selection records. It exposes two
native date controls and two 24-hour selectors, both initially 12:00 with no selected
dates. Hour options are unverified reference slots. Empty image panels and unknown
dataset-range text remain visible; only the chosen civil span/calendar-day count is
computed. No image API, availability service, capture timestamp, registration or
analysis result is invented. Future integration must replace unverified options with
authorized manifest-backed availability and frame IDs; zoom/slider remain future work.

Configuration responsibilities: camera profiles describe source/capture geometry
and semantics; `backend/app/config.py` describes application mode; Vite proxy/server
settings describe local serving; deployment secrets/storage/identity remain future
IT-owned configuration. `.env.example` documents shell exports and is not loaded
automatically. No camera coordinates, job executor or media import are added to
application configuration. There is no production or real multi-user mode.

## Source inventory boundary

The [source inventory contract](source-inventory.md) implements the first metadata
step on a distinct review branch from the verified foundation. Project/camera/source
IDs share one core validator. Content hashes never replace registration identity;
private authorized locations never enter public registration records. A small injected
VideoInspector protocol isolates native execution. Rates/durations preserve Fraction/
Decimal precision and unknown fields; no count is derived from duration × FPS.
Header-only probing can lack geometry. Two bounded hashes and file observations
reject observable mutation before the locked in-memory registration transaction.

This registry is not a database, authorization service, immutable source store,
decoder or job executor. Archives are fingerprinted without member inspection.
Future backend/CLI/job adapters must establish authorization, translate application
messages into DE/EN/TR, apply resource limits and revalidate source identity before
decoding. Source-inventory development adds no upload or source-management UI/API.

## Future data flow

The [camera schema](camera-profiles.md) and [timestamp recognition contract](timestamp-recognition.md)
extend decoding through independent ROI consumers. Recognition keeps raw/normalized/
parsed evidence separate, never combines fields into a verified capture timestamp,
and exposes explicitly local evaluation with labels outside generation. OpenCV/Tesseract
are optional native adapters, not application/database dependencies. Schema 1 and
its logical profile hashes remain compatible; OCR requires explicit schema-2 settings.

The [video ingestion contract](video-ingestion.md) implements sequential frame
consumption independently of application jobs. PyAV is an optional adapter, not an
OCR/CV dependency of frame consumers. One AVFrame supplies pixels and PTS; frames
are provisional until integrity/completion checks succeed. Normal EOF with unknown
count warns about unverified coverage. No camera time is inferred from media time.
ADR-008 remains Proposed for production native provisioning/resource isolation.

1. Authenticate and authorize the employee for a project/camera and import action.
2. Resolve a versioned profile; validate semantic configuration and safe input paths.
3. Inventory sources, hash originals and reserve a job/workspace with resource limits.
4. Enumerate decoded frames or safe archive members; record every disposition.
5. Extract/validate timestamp candidates, keeping uncertain cases in review.
6. Resolve duplicates/collisions, evaluate configured expected slots and build a
   revision in staging. No inferred timestamp fills a gap.
7. Verify manifest/accounting/integrity and atomically publish an immutable revision.
8. Serve authorized availability, images, review state and reports by immutable IDs.

The engine accepts explicit input/profile/output references; it never discovers
company files or scans private directories. Raw media, profile versions and derived
datasets are outside Git. Only synthetic configuration examples are committed.

## Job model and transaction boundaries

Proposed lifecycle: `queued -> running -> succeeded | failed | cancelled`, with
`cancellation_requested` recorded while a running job reaches a safe checkpoint.
Stages include inventory, decode, timestamp, validation, dataset and publication.
Progress events carry job/stage, processed counts, known/unknown total, warnings
and errors. Unknown totals must remain unknown. User-facing percentages are not
fabricated. Do not equate enumerated video frames with verified capture slots.

Engine operations will accept a cooperative cancellation token and progress sink
through framework-independent contracts. A local executor is sufficient initially;
application workers persist state/heartbeats and own subprocess timeout/termination.
Native operations need explicit deadlines because cooperative cancellation cannot
interrupt a stalled decoder by itself. Cancellation before publication discards or
quarantines staging, preserves originals and leaves published revisions unchanged.

Database transactions cannot atomically commit filesystem writes. The proposed
publication protocol writes verified immutable artifacts, then marks an indexed
revision published in a short application transaction. Readers only see published
revisions. Recovery reconciles orphaned staging/artifacts and incomplete publication
markers idempotently; automatic cleanup respects active jobs and audit/retention
policy. Concurrent publication uses unique revision keys and exclusive writes.

## Entity and storage separation

Proposed application entities: Project, Camera, ProfileRevision, InputSource, Job,
DatasetRevision, FrameRecord, CaptureSlot, ReviewDecision, Subset, UserMembership,
Report and AuditEvent. Names are conceptual, not an ORM schema. Project/camera IDs
are always explicit; a user must have project permission for every object lookup.

Filesystem: immutable source/derived image bytes and exportable manifests. Database:
application identity, authorization, job state, indexed metadata and review actions.
Versioned dataset manifests are portable provenance records; database indexes are
rebuildable from published manifests and audit/review records, with a documented
recovery protocol. Review decisions form new revisions rather than editing old
manifests. See [dataset-storage](dataset-storage.md) for proposed schemas and layout.

## Open decisions and evidence

IT must approve hosting, identity provider, role policy, TLS/secrets, storage quotas,
retention, backup and recovery targets. Engineering must validate decoder behavior,
timestamp evidence policy, manifest schema, native-tool versions, job resource
limits and registration accuracy before those features are accepted. ADR-002/003
remain Proposed; accepted ADRs capture explicit project constraints, not deployment
approval. No production security or analysis accuracy is claimed.

## Implemented timestamp validation boundary

The [timestamp validation engine](timestamp-validation.md) consumes recognition
evidence without FastAPI/React/database imports. It supplies review-first decisions,
calendar/identity/cadence/weekday/IANA checks, bounded explicit-order temporal context,
human action history and cancellable sequential integration. Ground truth belongs
only to benchmark scoring after runtime returns. There are no new processing API,
review UI, persistent jobs or dataset publication endpoints. Any future exposed
status/error/review flow must use centralized DE/EN/TR and shared Light/Dark/System.
