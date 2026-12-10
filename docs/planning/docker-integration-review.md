# Local Docker Compose integration review

## Scope and Git base

Feature: `feat/docker-integration`, created from verified clean main
`df71087df36476a8694e2661ef8493d47beb21e6`. Existing commit objects, metadata,
feature topology, recovery refs and remote configuration are preserved. No push.
Only synthetic workspace fixtures and this project's local images/containers were
used. Public Python/Node/Nginx images and PyPI/npm/Debian build downloads received
explicit user approval; no host packages, browser, model or private inputs were acquired.

## Implemented boundaries

Multi-stage installed Python engine/native runtime and React-to-Nginx images use
immutable base digests, existing reviewed dependency versions and explicit context
file allowlists. Runtime pins are a 19-package subset of the development lock.
FFmpeg/ffprobe and Tesseract English are installed inside the backend image only.
Actual runtime: Python 3.12.16, FastAPI 0.165.1, NumPy 2.5.5, OpenCV Headless
5.1.0.95, PyAV 16.0.1, Pillow 13.0.0, tzdata 2026.6, FFmpeg 5.1.9 and Tesseract 5.3.0.
Debian updates are resolved at build time; image pinning is not a package-mirror guarantee.

Only frontend `127.0.0.1:5173` is published. Backend is internal-only; one configured
proxy address is trusted without forwarded-header inference. Existing scope/origin/
write/evidence guards remain. Containers are non-root/read-only with tmpfs, capability,
CPU/memory/PID/log limits. Persistent synthetic results/cache/reviews are reused;
explicit operator mounts keep archive/config read-only and results separately writable.
The engine, UI/locales/themes and detection semantics are unchanged.

## Executed verification before integration

Docker commands used an isolated workspace `DOCKER_CONFIG=.build-tmp/docker-client`;
the normal operator commands use their existing authorized Docker configuration.
Sandbox-denied daemon access and local ASGI/HTTP operations used narrow command approvals.

| Command | Actual result |
| --- | --- |
| `docker compose config --quiet` | Passed |
| `docker compose build` | Both real images built; installed engine and `pip check` passed |
| `docker compose up --build -d` | Passed after correcting the network issues below |
| `docker compose ps` | Two healthy services; only frontend loopback host publication |
| `.venv/bin/python backend/tests/audit_docker_contexts.py` | Real no-network BuildKit exports: 61 backend and 49 frontend files; reviewed paths/content only |
| `.venv/bin/python backend/tests/smoke_docker.py` | Real HTTP/assets/catalog/run/event/day/evidence, unsafe-request checks and restart persistence passed |
| `env BAUFORTSCHRITT_LOCAL_CONFIG= BAUFORTSCHRITT_TRUSTED_PROXY_IP= .venv/bin/python -m pytest` | 457 passed; no skips |
| `npm test` in `frontend/` | 50 passed in eight files |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed; 53 transformed modules |
| `.venv/bin/python backend/tests/smoke_local.py` | Existing standalone backend/Vite HTTP smoke passed |
| `fish --no-config --no-execute` on extracted README/Docker-guide Fish blocks | Ten blocks parsed successfully; private workflow was not executed |

Initial Docker smoke preserved 19 files; the final rebuilt-image rerun preserved
20 files including the second explicit synthetic review. Hashes and modification
times, observations, review revision and image evidence remained unchanged across
restart. Synthetic demo: seven observations, one crane appearance event, date-only
and optional hour evidence, daily interval data and a manually reviewed milestone.
These are functional checks, not independent construction/OCR accuracy measurements.

The documented operator override was separately executed using generated workspace
images, operational dates and detector configuration. The actual container CLI
created `operator-synthetic-check` with one event; API/evidence retrieval passed.
Archive/config mounts were read-only, results writable as the unprivileged operator,
and an attempted source write was rejected. Services were recreated back in default
demo mode; the original demo review and observations survived without regeneration.

Network-disabled ephemeral containers with no inputs verified installed engine import,
native CV/video modules, Tesseract English, dependency consistency and non-root users.
Runtime `/app` contained only 13 backend Python files; no tests, Git, research,
private profile or source build tree. Frontend contained compiled assets without Node
or a source/dependency tree. Image sizes were approximately 1.44 GB and 103 MB
uncompressed; native FFmpeg dependencies account for much of the backend footprint.

## Findings resolved

- One new unit test incorrectly expected the POST guard on a GET-only route;
  corrected it to exercise the real review route. Focused rerun: 25 passed.
- Initial private subnet overlapped existing Docker address space; changed the
  generic default to `10.203.157.0/29`, retaining paired configurable overrides.
- An internal-only frontend network did not publish its host port on this daemon;
  added a frontend-only bridge while retaining internal-only backend connectivity.
- Actual BuildKit export caught permissive directory negations admitting synthetic
  tests/generated package metadata; replaced them with exact reviewed file allowlists.
- Disabled provenance attestations to avoid automatic Git-source metadata in images.

## Remaining gates

Workspace Chromium was unavailable; browser execution was not performed or downloaded.
Static HTTP/assets/API checks and existing React component/live-HTTP tests are not
browser execution. Windows/Docker Desktop and SELinux-enforcing host bind permissions
remain independently unverified. No real-data usefulness/security/accuracy claim,
company production-host approval, authenticated multi-user access, TLS, tested
backup policy or disk-quota/hostile-media certification is established.

Before the authorized `--no-ff` merge, inspect the complete feature/staged diff, verify
the original research/exclusion hashes and clean feature state. Verify merged main
has the identical feature tree and correct two-parent topology, then rerun the
container smoke from main. The final report records actual merge/commit hashes and
post-merge results. No historical commit rewrite or remote publication is authorized.
