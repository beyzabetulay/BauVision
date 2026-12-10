# Historical foundation execution and review record

This is the first task's snapshot, before the follow-up authorized application
scaffolding, dependency downloads and scoped Git approvals. Statements about current
state/blockers below refer to that earlier snapshot, not today's delivered branch.
See the [completion review](foundation-completion-review.md) for updated findings,
implementation and verification. The original evidence is retained for auditability.

Date: 2026-12-04. Scope: foundation only. This record distinguishes working-tree
deliverables from Git/release completion. No next feature has been started.

## Git state and blocker

- Current branch: unborn `main`, with no commits. `chore/project-foundation` was not
  created because Git metadata is read-only.
- Initial inspection: original `.gitignore` already staged; research scripts and
  `requirements.txt` untracked. No initial commit existed to preserve.
- `git diff --cached --check` succeeded for that pre-existing staged baseline.
- Attempted `git commit -m "chore: establish initial data exclusions"` failed with
  `fatal: Unable to create '.../.git/index.lock': Read-only file system` (exit 128).
- No commits were created. Commit hashes/messages for successful commits: **none**.
  No staging, branch creation, merges, history rewrites, remotes or pushes followed
  that failure. No elevated permissions were requested.
- `.gitignore` is now `AM`: its original staged content is preserved, while the
  consolidated working-tree version is unstaged. New foundation files are untracked.
  This is reviewable content, not a clean committed foundation branch.

The requested branch/commit deliverable remains blocked. See the
[development workflow](development-workflow.md) for six pending logical commit
groups after the initial exclusion baseline. Do not stage existing pilot scripts
or research requirements as an accidental part of those groups.

## Created and modified files

Modified: `.gitignore` only. It retains relevant exclusions, removes duplicates,
protects nested output directories, adds case-insensitive media/schedule/archive
extensions, and excludes repository-local credential/agent settings and test scratch.

Created (31 files): `.env.example`, `README.md`, `CHANGELOG.md`, `AGENTS.md`, `pyproject.toml`,
the synthetic profile, all three package files, four test/fixture files and all
documentation files shown below. Existing experiments and `requirements.txt` are
unchanged. No real data or generated analysis outputs were created.

## Final source/documentation tree

The tree omits Git internals, virtual environment, ignored tool/configuration
directories and generated pytest caches. `reports/` and `results/` are existing,
ignored directories; their contents were not inspected.

```text
Baufortschritt/
├── .env.example
├── .gitignore
├── AGENTS.md
├── CHANGELOG.md
├── README.md
├── pyproject.toml
├── requirements.txt                         # existing research snapshot, unchanged
├── configs/
│   └── profiles/synthetic-camera.toml
├── src/
│   └── baufortschritt/
│       ├── __init__.py
│       └── core/
│           ├── __init__.py
│           └── config.py
├── tests/
│   ├── conftest.py
│   ├── fixtures/README.md
│   ├── integration/test_foundation.py
│   └── unit/test_config.py
├── docs/
│   ├── architecture/
│   │   ├── dataset-storage.md
│   │   └── system.md
│   ├── decisions/
│   │   ├── README.md
│   │   ├── ADR-001-modular-monorepo.md
│   │   ├── ADR-002-company-controlled-deployment.md
│   │   ├── ADR-003-dataset-storage-architecture.md
│   │   ├── ADR-004-git-branching-and-commits.md
│   │   ├── ADR-005-processing-application-separation.md
│   │   ├── ADR-006-configuration-driven-camera-profiles.md
│   │   └── ADR-007-timestamp-provenance-and-validation.md
│   ├── planning/
│   │   ├── development-workflow.md
│   │   ├── foundation-review.md
│   │   └── roadmap.md
│   ├── requirements/
│   │   ├── frontend.md
│   │   ├── functional.md
│   │   └── non-functional.md
│   ├── research/ocr-experiments.md
│   └── user-guide/README.md
├── experiments/                             # existing, unchanged and untracked
│   ├── 01_video_analysis/
│   ├── 02_image_quality/
│   │   ├── create_validation_sheet.py
│   │   ├── ocr_benchmark.py
│   │   ├── ocr_hour_benchmark.py
│   │   └── ocr_split_benchmark.py
│   ├── 03_registration/
│   ├── 04_change_detection/
│   ├── 05_ifc_projection/
│   └── 06_temporal_analysis/
├── reports/                                 # ignored
└── results/                                 # ignored
```

No empty frontend/backend/deployment stacks were initialized. Planned target
directories and responsibilities are described in the system architecture.

## Architecture decisions

Accepted explicit project constraints: ADR-001 modular monorepo; ADR-004 reviewed
branch/commit workflow; ADR-005 engine/application separation; ADR-006 versioned
camera profiles; ADR-007 timestamp provenance and validation. Proposed: ADR-002
deployment topology/operations and ADR-003 concrete dataset/storage design. These
statuses do not imply implementation of the pipeline or approval by company IT.

## Executed verification

Environment: existing `.venv`, Python 3.12.16, pytest 9.2.0 on Linux.

```bash
.venv/bin/python -m pytest
```

Initial result: **31 passed in 0.15s**, exit 0. Final post-review result:
**31 passed in 0.14s**, exit 0. Tests cover rejected schema/identifier/range inputs,
sanitized configuration errors, immutable loaded values, non-mutating example
loading and isolated engine loading with optional API/ORM/CV imports blocked.
They do not execute OCR, media decoding, web/API/database operations or DST logic.

Standalone import/profile check, independent of pytest's `src` path configuration:

```bash
PYTHONPATH=src .venv/bin/python -B -c "from pathlib import Path; from baufortschritt.core.config import load_camera_profile; load_camera_profile(Path('configs/profiles/synthetic-camera.toml')); print('import/profile smoke: OK')"
```

Result: `import/profile smoke: OK`, exit 0.

```bash
git diff --check
git diff --cached --check
```

Both returned exit 0 with no whitespace errors. The cached check covers only the
original staged ignore baseline, not the new untracked files. A separate local
Python audit checked all 32 authored files for trailing whitespace/final newlines,
Python/TOML syntax, credential markers and authorized path boundaries: passed.
It also verified 33 relative Markdown links and 80 unique requirement definitions.
`git check-ignore --no-index --stdin` classified all 29 excluded and 7 visible
synthetic paths as expected, including uppercase media, nested output paths, local
profiles, credentials and the visible `.env.example`/synthetic example.

## Security checks and scope

- Inspected only authorized repository metadata, source, configuration and dependency
  text; no company media, images, IFC files, schedules or output contents were opened.
- Redacted literals/comments when reviewing existing experiment code; source-literal
  checks found no absolute private paths, HTTP URLs or common credential markers.
  Fixed pilot labels remain a reason not to stage those scripts automatically.
- Retained `.env.example` as placeholder-only; excluded local env files, keys,
  credential directories, media, schedules, datasets, analysis outputs and caches.
- Tests use synthetic inputs with generated files under ignored `.pytest_tmp/` inside
  the workspace. The isolated subprocess runs local Python only.
- No network/API/cloud/telemetry tools, package installation, real data processing,
  elevated permissions or writes outside the workspace were used.
- Final ignore checks, candidate-content review, Markdown link/requirement-ID checks
  and whitespace checks passed as recorded above. The limited credential-marker scan
  found no matches in authored candidates; it is not a comprehensive security audit.
  No new files could be staged or reviewed as staged diffs due to the Git blocker.

## Known limitations and unresolved decisions

The foundation validates profile structure, not timezone existence/DST, timestamp
format semantics, ROI/image compatibility or operating windows. Direct dataclass
construction bypasses loader validation. Identifiers are syntax-checked, not a
complete Windows-safe storage-path policy. The pipeline, timestamp OCR, job executor,
manifests, storage, API/UI/database, identity and authorization remain future work.

Setuptools/build are absent; no wheel/editable-install check or dependency
installation was attempted. Windows execution, native FFmpeg/Tesseract availability,
performance, accessibility, backup/restore and production security are unverified.
The existing research requirements are not a reproducible engine/deployment lock.

IT decisions: hosting, identity provider, role policy, TLS/secrets, storage platform,
quotas, retention and backup RPO/RTO. Engineering/product decisions: manifest/API
schemas, archive formats, frame grouping, timestamp evidence rules, independent OCR
validation/thresholds, camera schedules and operational limits. CV and P6/IFC
interpretation require separate validated evidence. The supplied 19/19 hour pilot
with repeats/12 unique hours is not production accuracy.

Recommended next branch after foundation review: `feat/source-inventory`. It has
not been created and no next-feature implementation is authorized by this record.
