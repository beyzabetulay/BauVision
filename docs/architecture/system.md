# System architecture

## Current scope

Baufortschritt is a modular local application for camera-based construction
observations and a daily evidence-linked event timeline. The framework-independent
Python engine supplies configuration, source inventory, sequential video decoding,
timestamp evidence/validation and construction-event analysis. FastAPI serves
precomputed results; React consumes same-origin REST. No production database,
authentication, worker broker or IFC/P6 processing is implemented. Optional local
Compose deployment is documented in the [Docker guide](../user-guide/docker.md).

```mermaid
flowchart TD
    Images[Existing image archive + reviewed dates] --> CLI[Local operator analysis CLI]
    Profiles[Versioned detector / camera configurations] --> CLI
    CLI --> Engine[Framework-independent Python engine]
    Engine --> Native[Optional local OpenCV / NumPy / Pillow]
    Engine --> Results[Bounded local JSON results + feature cache]
    Browser[React / TypeScript / Vite] -->|same-origin REST| API[FastAPI local scoped adapter]
    API --> Results
    API -->|registered IDs + integrity checks| Images
    API --> Reviews[Append-only manual review revisions]
```

Only code with a defined responsibility is created. The engine imports no FastAPI,
React, SQLAlchemy, backend/frontend or experiments. Optional native libraries load
inside relevant adapters; base configuration/time/event contracts remain usable
without those stacks. Backend application services own local access configuration
and translate engine records into API behavior. The frontend receives IDs, not roots.

## Module responsibilities

| Area | Implemented responsibility |
| --- | --- |
| `core` | Immutable versioned camera profiles, shared portable identifiers and pinned IANA validation |
| `ingestion` | Authorized source references, bounded fingerprints, header-only ffprobe and optional sequential PyAV frame consumers |
| `timestamps` | Independent raw/normalized/parsed OCR evidence, configurable crops/strategies, bounded Tesseract and label-isolated evaluation |
| `timestamps/validation` | Review-first calendar/identity/cadence/weekday/zone checks, bounded explicit-order chronology, manual contracts and cancellable streaming |
| `events` | Existing-image archive/date adapter, actual configured crane analysis, temporal candidates, daily summaries, feature/result persistence and operator CLI |
| `backend/app/api`, `services`, `config` | Local health/catalog and scoped precomputed run/event/day/image/review access with explicit authorized roots |
| `frontend/src` | Existing layout/selectors/comparison scaffold; Bautagebuch and daily Ist-Gantt; shared locale/theme/formatters |
| `tests`, `backend/tests`, `frontend/tests` | Synthetic engine/native/CLI/ASGI/component tests, separate browser specs and bounded HTTP smoke |
| `experiments` | Preserved local research, never imported by production |

## Supporting profiles and timestamps

[Camera profiles](camera-profiles.md) preserve schema-1 loading and canonical hashes.
Schema 2 adds configurable OCR evidence. Project/camera/source identifiers use one
validator; private source locations remain outside public registration records.
Profile files are bounded UTF-8 TOML. Unsafe zones/formats/regions/limits fail before
native processing; dimensions are checked explicitly. The declared pinned tzdata
is used instead of host TZPATH. None of those checks certifies capture correctness.

[Video ingestion](video-ingestion.md) preserves same-frame RGB/PTS and one-based
presentation ordinals, repeated frames, rational time bases and explicit incomplete
coverage. PTS is media position, never camera time. Synchronous consumers have
separate time budgets. Cancellation/native limits are cooperative, not hard isolation.

[Recognition](timestamp-recognition.md) retains independent date/hour/optional weekday
candidates, every attempt/conflict, raw evidence and full frame/profile provenance.
[Validation](timestamp-validation.md) defaults to review. Provisional consistency is
not independent truth; confidence or PSM agreement alone never certifies a candidate.
Ground-truth labels belong only to evaluation after runtime decisions return.

Construction observations use a minimal [existing-archive adapter](construction-events.md):
reviewed day-only mappings, optional reliable hour or exact supplied time, explicit
unknowns and independent operational adoption of dates. No OCR run, weekday or
complete hour is required. Existing recognition/validation hour-only policies are
unchanged; exact manually supplied minutes/seconds are not discarded.

## Construction-event flow

The operator supplies an already existing image root/index, reviewed date mapping,
configuration and a new result run ID. Images are processed one at a time; sparse
sampling/refinement and content/configuration-aware caching are explicit. The first
real detector measures configured red crane-mast pixels and height-band support,
with limited visibility indicators. Missing red is not reliable absence without
reviewed visibility; UNKNOWN never becomes ABSENT through temporal context.

Temporal candidates retain absence/presence bounds, unknowns, capture independence,
gaps, conflicts and limitations. Daily summaries preserve mixed states and
unprocessed images. Only configured expected ranges imply missing days. Automatic
first-visible events remain review-required; no installation/completion/removal or
overall progress is inferred. Manual observations/verified days/corrections are
separate provenance and append history without changing original automatic records.

The small local result store uses schema/digest envelopes, exclusive complete-file
publication and bounded optimistic review revisions. It persists across restarts;
it is not ADR-003's comprehensive master dataset or a new database architecture.
Existing images are never re-extracted/copied by analysis. See the [event specification](construction-events.md)
for limits, failures, recovery, cache identity, API paths and semantics.

## Application scope and local safety

Default catalog/health report synthetic development. Production mode is rejected.
`BAUFORTSCHRITT_LOCAL_CONFIG` explicitly opts into configured results/authorized
project/camera/source/archive roots, without exposing those paths to the browser.
Non-synthetic operation additionally has a distinct local-operator catalog/notice.
The legacy `/api/v1/demo/catalog` URL supports this mode for selector compatibility.
No automatic directory discovery, upload endpoint, analysis job endpoint or browser
filesystem path input exists. Interactive CDN-backed API docs remain disabled.

Event routes require loopback peer (or one explicitly configured RFC1918 IPv4 proxy)
and allowed Host/Origin, reject cross-site/
forwarded requests and require a custom JSON write header. Body limits, scope
binding, safe relative references, content rechecks and same-origin images constrain
local handling. This is not authenticated multi-user authorization or hostile-file
isolation. Do not expose Vite/API on a LAN, externally proxy/tunnel private access, or deploy
anonymous company data. Reviewer references are audit labels, not proven identities.

All processing/storage remains local, with no external API, model download,
telemetry exporter or cloud data storage. Agent development uses only synthetic
workspace fixtures. Operator runtime support for external authorized paths does
not expand agent permissions. Private outputs/profiles/labels remain outside Git.

Compose publishes only Nginx `127.0.0.1:5173`; FastAPI has no host mapping and is
attached solely to an internal network. Nginx additionally has a bridge network
for host publication. It strips forwarding headers; Uvicorn proxy-header inference
is disabled. The backend trusts only the configured Nginx internal address, preserving
all existing origin, scope, safe-image and explicit-write checks. This is a local
transport exception, not authentication. Static assets have no CDN/runtime downloads.
The frontend bridge itself is not an outbound firewall.

Both services are non-root, drop capabilities, use read-only roots/tmpfs and have
resource/log limits and health checks. A named volume preserves the existing demo,
results/cache/reviews. Explicit operator overrides bind a narrowly authorized archive
and configuration read-only, with separate writable results. The engine is unchanged;
`backend/container.py` owns one-time demo bootstrap, rejects incomplete persisted
state and reuses original evidence/review revisions on restart. Build contexts use
explicit reviewed file allowlists, and provenance attestations are disabled to avoid
embedding automatic Git-source metadata. New source files require allowlist review.

## Frontend preferences and semantics

Hash navigation retains existing routes and adds journal (twelve pages total).
Project/camera, comparison selections and event filters live above page components.
DE default, EN and TR resources have centralized key parity. Light default, Dark
and System share semantic tokens; System follows live OS/browser changes. The
compact header theme control and Settings stay synchronized. Locale/theme persist
in localStorage with session-only fallback. Scope/date/hour intent persists across
navigation/preferences in memory; it is not restored on page reload.

Civil selections remain canonical ISO strings; shared formatters use a UTC anchor
only for display, not invented capture instants. Exact supplied timestamps display
in the camera zone. Hours are shown only when available, labeled as buckets where
appropriate. Current time in the header is an audit/display clock, not capture evidence.
Bautagebuch shows actual REST results, evidence, features, history, manual entry and
review. Terminplan separates confirmed-day milestones, appearance uncertainty,
unresolved dates and explicitly supplied manual duration spans; Soll is unavailable.

Bildvergleich remains an independent controlled selection scaffold with two dates,
reference hours, empty image panels and unknown dataset range. New event image
retrieval does not silently implement comparison availability, preferred-hour
replacement, registration/zoom/slider or quantitative change interpretation.

## Deferred architecture and release gates

[Dataset storage](dataset-storage.md)/ADR-003 remains Proposed and deferred as a
mandatory prerequisite. Its immutable source/frame/slot/manifests and publication
requirements remain valuable when a concrete product need warrants that scope.
Future authenticated application entities may include projects, memberships,
profiles, source registrations, dataset revisions, reviews, reports and schedule
activities. SQLAlchemy/PostgreSQL/Alembic and company deployment choices remain
proposals, not current runtime requirements. No Redis/Celery/microservice split is
justified by this slice.

Any future job execution must retain framework-independent progress/cancellation,
explicit partial outcomes and short application transactions. Native hard limits,
filesystem/database recovery, concurrency/durability and immutable dataset publication
need their own evidence. Real multi-user service requires authenticated project
policy before private media access; local safeguards do not satisfy that gate.

IT/product must approve identity/roles, hosting/networking, retention/backups,
restore targets, quotas/native isolation and licensing/publication. Independent
detector/temporal usefulness, accessibility/browser and Windows checks remain open.
The primary roadmap is visual observability → evaluated methods → event diary →
daily Ist → further detectors → optional approved local models → IFC/P6 → Soll–Ist.
No further feature starts automatically. See [ADR-011](../decisions/ADR-011-local-construction-event-slice.md).
