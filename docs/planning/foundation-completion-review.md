# Foundation completion review

Historical snapshot before UI refinement. The [UI refinement review](ui-refinement-review.md)
records later English localization, reusable themes and comparison controls; the
counts and unimplemented-control statements below describe the earlier delivery.

Review date: 2026-12-04. Scope: existing foundation review, configuration corrections,
minimal local application scaffold, independent verification and local Git delivery.
The [historical report](foundation-review.md) is retained as the earlier task snapshot.
No dataset-pipeline feature has been started.

## Review coverage and baseline

Inspected source layout, engine/package metadata, dependency declarations, profile
loading/types, existing tests, all requirement definitions, architecture/storage,
ADRs, ignore rules, agent instructions, README/changelog, workflow and roadmap.
Existing branches/history/status were inspected before mutation: main was unborn,
only the original ignore file was staged, and foundation/research files were untracked.
The historical 31-test claim was independently rerun: **31 passed in 0.14s**.
No claim of a previously built package, working UI or backend was accepted as evidence.

No Critical defect was observed in the reviewed synthetic scope. This is not a
comprehensive security audit or production readiness certification.

## Findings and disposition

| ID | Severity | Type | Finding and resolution |
| --- | --- | --- | --- |
| REV-001 | High | Current task scope gap, not a defect against the earlier restricted scope | Frontend/backend scaffolds were absent. Added only local health/demo REST, eleven-page React shell, synthetic selectors, centralized DE/TR and honest unavailable states. |
| REV-002 | Medium | Configuration contract weakness, previously disclosed | Unknown IANA zones and arbitrary format strings passed structural loading. Now use bundled pinned tzdata and a documented portable numeric date/hour grammar; reject unsafe/unknown zones and unsupported/repeated directives. Actual capture/DST evidence remains future work. |
| REV-003 | Medium | Validation bypass, previously disclosed | Direct frozen-dataclass construction bypassed loader checks. Both construction paths now enforce invariants; mutable format lists and wrong region types fail. |
| REV-004 | Medium | Cross-platform robustness | Syntax-valid IDs could be Windows reserved devices. Reject those identifiers now; full storage containment/path-length/filesystem validation remains an ingestion/storage gate. |
| REV-005 | Medium | Input robustness | Profile parsing had no size limit. Read at most 64 KiB plus one sentinel byte; reject oversized, malformed and non-UTF-8 input without exposing supplied values/paths. The caller still selects an authorized config path. |
| REV-006 | Low | Weak/incidental test | A test assumed date/hour rectangles must not overlap. Overlap is valid; replaced it with actual image-dimension bounds and added exact-boundary/overflow failure cases. |
| REV-007 | Low | Proposed-spec ambiguity | Normalized digest exclusions omitted revision IDs/physical paths, risking circular or location-dependent definitions. Explicitly exclude them and compute digest before assigning revision ID; canonical serialization remains proposed. |
| REV-008 | Low | Documentation drift after expanded authorization | Earlier instructions prohibited scaffold/Git escalation and described all application code as absent. Updated active docs/agent rules, preserving the original report as historical evidence. |
| REV-009 | Informational | Verification gap, not a false prior claim | Wheel building was previously unavailable. Approved project-only build tools now build a wheel; import smoke verifies the installed wheel location, not the source tree. |
| REV-010 | Informational | Research confidentiality | Four scripts contain fixed crops/pilot assumptions; the hour benchmark contains embedded pilot annotations. Marker scans do not authorize staging. Preserve all scripts unchanged and untracked; production never imports them. |

ADRs were not silently superseded. ADR-006 records the validation/tzdata amendment
and why a portable runtime dependency is justified. ADR-001/004/005/006/007 retain
the explicit accepted constraints; ADR-002 deployment and ADR-003 concrete storage
remain Proposed. The engine has no API, ORM, database or experiment dependency.

## Implemented application boundary

Backend: application settings, versioned REST routes, response schemas and a
synthetic-only catalog use case. Health identifies synthetic mode and missing
authentication. Production mode is rejected. Local launch binds loopback and validates
hosts; no wildcard CORS, file discovery, media/upload/job routes, database or API
docs CDN. These safeguards are not authentication or project authorization.

Frontend: dashboard, projects, cameras, data import, processing, archive, comparison,
quality, schedule, reports and settings. Only navigation, synthetic scope selection,
locale switching and local API states are functional. All future business pages say
planned/unavailable. No progress percentages, schedule deviations or image counts
are fabricated. Locale changes preserve scope/page; changing project clears camera.
Dates in the header represent today, not capture timestamps. Calendar comparison,
zoom/slider and stored-image retrieval remain future requirements.

Settings are separated: profiles for camera semantics; backend config for application
mode; Vite for local serving/proxy; future IT-owned deployment settings for secrets,
hosting and identity. Future jobs retain the architecture's framework-independent
progress/cancellation/executor boundaries; no placeholder executor or broker exists.

Traceability: FR-PRJ-003/004 (partial), FR-APP-001/005 (scaffold scope), FE-SCF-001–006,
NFR-MNT-001, NFR-EXT-001 and NFR-TST-001. Original requirement IDs are preserved;
new scaffold IDs do not assert completion of future business criteria.

## Executed verification

Existing project environment: Python 3.12.16, pytest 9.2.0, Node 24.22.3, npm 11.19.1.
Scoped PyPI/npm downloads were explicitly approved. Project dependencies/caches
stay inside `.venv`, `frontend/node_modules`, `.pip-cache` and `frontend/.npm-cache`.
No system packages/browser binaries were installed. npm install hooks/audit/update
notifications were disabled. Python development pins record the selected 26-package
closure; npm records package integrity. Python production hashes/Windows resolution
remain future work. The FastAPI closure includes the OpenTelemetry API dependency;
this application configures/invokes no SDK, exporter or telemetry endpoint.

| Command (root unless noted) | Executed result |
| --- | --- |
| `.venv/bin/python -m pytest` | **68 passed**, 0 failures, no warnings; includes 63 engine and 5 backend checks |
| `npm test` (`frontend/`) | **15 passed** across 3 files: navigation, scope/locale persistence, API errors/empty states, timeout/cancellation and malformed responses |
| `npm run build` (`frontend/`) | TypeScript check and Vite production build passed; generated dist is ignored |
| `npm run test:e2e -- --list` (`frontend/`) | 1 browser integration spec discovered; no browser execution claimed |
| `.venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir check` | No broken requirements found |
| `npm ls --depth=0 --offline` (`frontend/`) | All declared direct dependencies resolved locally |
| `.venv/bin/python backend/tests/smoke_local.py` | Real loopback backend health, Vite HTML and proxied synthetic catalog passed; processes stopped |
| `TMPDIR="$PWD/.build-tmp" .venv/bin/python -m build --wheel --no-isolation` | Engine wheel built without registry access; distribution includes engine only |

An initial synchronous TestClient run stalled in the sandbox's cross-thread event
loop portal and was stopped; a bounded diagnostic run timed out (exit 124). A narrowly
approved repeat passed with a framework deprecation warning. The final tests use
HTTPX ASGITransport/asyncio directly, pass in the sandbox and emit no warning. The
first live-server smoke hit sandbox `listen EPERM`; the narrowly approved loopback
smoke passed. Git writes likewise required approved local command execution. These
environmental failures are not counted as successful test executions.

A pip consistency-check invocation omitted a cache flag and warned while probing
the default cache location outside the workspace. Its cache was disabled; no cache
contents were read or written. The check was repeated with `--no-cache-dir` as shown
above, with no warning. All dependency installations used repository-local caches.

The installed-wheel smoke uses a repository-local target and isolated Python with
an explicit target import path; it checks the module's origin and loads the synthetic
profile. Exact offline commands:

```bash
TMPDIR="$PWD/.build-tmp" .venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --upgrade --target .build-tmp/wheel-smoke dist/baufortschritt-0.1.0-py3-none-any.whl
.venv/bin/python -I -B -c "from pathlib import Path; import sys; root=Path.cwd(); target=root/'.build-tmp/wheel-smoke'; sys.path.insert(0,str(target)); import baufortschritt; assert Path(baufortschritt.__file__).resolve().is_relative_to(target.resolve()); from baufortschritt.core.config import load_camera_profile; load_camera_profile(root/'configs/profiles/synthetic-camera.toml').validate_for_image(260,60); print('installed wheel import/profile smoke: PASS')"
```

Both passed. Final candidate audit: **75 files**, **37 relative Markdown links**,
**86 unique requirement IDs**, Python/TOML/JSON syntax, trailing whitespace/final
newlines and limited credential-marker scan passed. All npm package resolutions
use the approved registry and carry integrity values. Ignore verification passed
for **35 excluded** and **11 visible** synthetic paths. Staged diffs are reviewed
per logical commit with `git diff --cached --check`; generated analysis artifacts
are never Git candidates. These scans are limited safeguards, not a security certification.

## Security and preservation

- No real company input/output was opened, processed, copied or transmitted. All
  app metadata and tests are synthetic. No external runtime API/storage/processing
  or global Git configuration was used.
- Source-only marker review found no common private-path/URL/credential markers in
  the four experiments; fixed pilot annotations remain excluded. SHA-256 checks
  confirm those four scripts are unchanged from the start of this follow-up.
- Reviewed dependency metadata/locks and explicit source/docs candidates; never
  stage the virtual environment, node_modules, caches, media, schedules, credentials,
  scratch outputs, experiments or the unchanged research dependency snapshot.
- Ignore safeguards include uppercase media/schedule/archive variants, nested
  outputs, local profiles, credentials and repository-local tool/browser caches.
  They complement manual review, not certify confidentiality.
- No remote was added/modified, no push, no permission change, no history rewrite
  or automatic merge occurred. Main retains only the original exclusion baseline.

## Local delivery and remaining gates

Review branch: `chore/project-foundation`. Initial baseline:
`207835e chore: establish initial data exclusions`. Foundation changes are split into
explicitly reviewed commits for ignores, requirements, architecture, engine/test
infrastructure, backend, frontend and completion/workflow documentation. Exact
hashes are reported from the final local log; this document's own commit hash is
necessarily recorded by Git after writing it. Research scripts and requirements.txt
remain intentionally untracked, so their presence in final status is expected.

| Recorded commit | Subject |
| --- | --- |
| `207835e` (main baseline) | `chore: establish initial data exclusions` |
| `90f2fea` | `chore: consolidate repository ignore rules` |
| `f2a3aa4` | `docs: define project scope and requirements` |
| `fd2804b` | `docs: document system architecture and decisions` |
| `2aa7cb4` | `chore: initialize validated processing engine` |
| `0c0dbaf` | `test: establish synthetic engine test infrastructure` |
| `f3ed58a` | `feat: scaffold local synthetic backend` |
| `13e4b21` | `feat: add bilingual application shell` |

The final documentation commit records this review, active workflow/agent rules,
README/changelog, roadmap, research summary and German help plan; its hash is in
the final delivery response and local log.

Unimplemented release gates (not defects in a local synthetic scaffold):

| Priority | Future gate |
| --- | --- |
| High | Authentication, project-level authorization and identity/session policy before real multi-user data access |
| High | Approved company hosting, secrets/TLS, backup/restore and retention before deployment |
| Medium | Ingestion accounting, native-tool validation, storage containment/publication, timestamp evidence/DST and safe retries before dataset release |
| Medium | Independent OCR validation and approved CV/calibration metrics before accuracy, progress or volume claims |
| Medium | Actual Playwright/browser, Windows, accessibility and performance/resource validation before release |
| Informational | Database/SQLAlchemy/Alembic, deployment Compose and long-running executor remain architectural targets, not prematurely initialized |

Recommended next branch after human review: `feat/source-inventory`. Do not begin it
without explicit authorization. A single camera still cannot establish reliable
metric excavation volumes or complete construction progress without supporting evidence.

## Final maintained source tree

The 75 reviewed source/configuration/documentation files below form the delivered
foundation. Existing experiments and research requirements remain unchanged
and intentionally untracked; ignored runtime/caches/output directories are omitted.

```text
Baufortschritt/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   └── routes.py
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   └── application.py
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   └── demo_catalog.py
│   │   ├── __init__.py
│   │   ├── config.py
│   │   └── main.py
│   ├── tests/
│   │   ├── smoke_local.py
│   │   └── test_application.py
│   └── __init__.py
├── configs/
│   └── profiles/
│       └── synthetic-camera.toml
├── docs/
│   ├── architecture/
│   │   ├── dataset-storage.md
│   │   └── system.md
│   ├── decisions/
│   │   ├── ADR-001-modular-monorepo.md
│   │   ├── ADR-002-company-controlled-deployment.md
│   │   ├── ADR-003-dataset-storage-architecture.md
│   │   ├── ADR-004-git-branching-and-commits.md
│   │   ├── ADR-005-processing-application-separation.md
│   │   ├── ADR-006-configuration-driven-camera-profiles.md
│   │   ├── ADR-007-timestamp-provenance-and-validation.md
│   │   └── README.md
│   ├── planning/
│   │   ├── development-workflow.md
│   │   ├── foundation-completion-review.md
│   │   ├── foundation-review.md
│   │   └── roadmap.md
│   ├── requirements/
│   │   ├── frontend.md
│   │   ├── functional.md
│   │   └── non-functional.md
│   ├── research/
│   │   └── ocr-experiments.md
│   └── user-guide/
│       └── README.md
├── frontend/
│   ├── src/
│   │   ├── api/
│   │   │   └── client.ts
│   │   ├── components/
│   │   │   ├── LanguageControl.tsx
│   │   │   ├── MetricCard.tsx
│   │   │   └── WorkspaceSelector.tsx
│   │   ├── hooks/
│   │   │   ├── useDemoCatalog.ts
│   │   │   └── useRoute.ts
│   │   ├── layouts/
│   │   │   └── AppShell.tsx
│   │   ├── locales/
│   │   │   ├── de/
│   │   │   │   └── index.ts
│   │   │   ├── tr/
│   │   │   │   └── index.ts
│   │   │   └── index.tsx
│   │   ├── pages/
│   │   │   ├── Dashboard.tsx
│   │   │   └── PlannedPage.tsx
│   │   ├── types/
│   │   │   └── application.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── tests/
│   │   ├── e2e/
│   │   │   └── application.spec.ts
│   │   ├── App.test.tsx
│   │   ├── catalog-lifecycle.test.tsx
│   │   ├── client.test.ts
│   │   ├── fixtures.ts
│   │   └── setup.ts
│   ├── .npmrc
│   ├── index.html
│   ├── package-lock.json
│   ├── package.json
│   ├── playwright.config.ts
│   ├── tsconfig.json
│   └── vite.config.ts
├── src/
│   └── baufortschritt/
│       ├── core/
│       │   ├── __init__.py
│       │   └── config.py
│       └── __init__.py
├── tests/
│   ├── fixtures/
│   │   └── README.md
│   ├── integration/
│   │   └── test_foundation.py
│   ├── unit/
│   │   └── test_config.py
│   └── conftest.py
├── .env.example
├── .gitignore
├── AGENTS.md
├── CHANGELOG.md
├── README.md
├── pyproject.toml
└── requirements-dev.lock
```
