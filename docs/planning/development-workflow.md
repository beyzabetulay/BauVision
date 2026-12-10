# Development, Git and contribution workflow

## Boundaries and configuration

Stay inside `/home/beyza/Projects/Baufortschritt`, preserve existing work and use
synthetic fixtures only. Follow [AGENTS.md](../../AGENTS.md). Registry access requires
explicit approval; all approved installs/caches stay in the repository. No system
packages, private files, external processing/storage, telemetry, remotes or pushes.

Camera profiles belong in `configs/profiles`; application mode belongs in
`backend/app/config.py`; local server/proxy settings belong in Vite configuration;
future deployment credentials/identity/storage require company IT decisions.
`.env.example` documents shell exports and is not loaded automatically. The local
backend accepts `BAUFORTSCHRITT_ENV=development` or `test` with synthetic defaults. Explicit local-operator TOML can bind authorized existing
images/results through a loopback-only workflow; see the [construction guide](../user-guide/construction-events.md). It rejects production mode. Authentication/authorization are not implemented.

## Provisioning after explicit registry approval

Python 3.12+ and Node 22.12+ are required. Use a project-local virtual environment;
do not install system packages or modify global tool configuration. The task used
the existing `.venv` and approved project-only dependencies. On future approved
provisioning runs, from the repository root:

```bash
mkdir -p .build-tmp
TMPDIR="$PWD/.build-tmp" .venv/bin/python -m pip --isolated --disable-pip-version-check --cache-dir .pip-cache install --only-binary=:all: -r requirements-dev.lock
TMPDIR="$PWD/.build-tmp" .venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-build-isolation --no-deps -e .
```

The second command is local-only and installs the engine; it does not install
application source as a separate backend distribution. In `frontend/`:

```bash
npm ci --ignore-scripts --no-audit --no-fund --cache .npm-cache
```

Do not run these registry commands without approval. The Python lock pins the
reviewed Linux dependency closure, including tests/build tools, without artifact
hashes. It is not a production or Windows provisioning guarantee. npm locks include
integrity hashes. Package install hooks/audit/update notifications are disabled by
repository-local npm configuration; no global configuration is changed. The chosen
FastAPI closure includes the OpenTelemetry API dependency but no SDK/exporter is
configured or invoked by this application. Runtime tests use no external service.
`requirements.txt` remains an untouched research snapshot, separate from app pins.

Sequential video decoding uses optional `video` extra `av==16.0.1`. The user approved
a binary-only PyAV download into `.build-tmp/decoder-wheels` with `.pip-cache`, then
an offline install into the existing `.venv`; no system libraries/NumPy were added.
The development pin list includes it so a fully provisioned engine test environment
runs native video cases. Base imports/inventory still work without it. Registry access
for future provisioning remains separately approval-gated. Record PyAV and linked
library versions independently from CLI FFmpeg/ffprobe; do not assume they match.

Recognition reuses the already-installed NumPy 2.5.5/OpenCV Headless 5.1.0.95 as
optional `ocr` extra/development pins. Do not install a duplicate OpenCV GUI variant.
Tesseract 5.5.5/English data were inspected through local executable output only;
no registry or system installation was needed. Future provisioning/language-data
changes still require explicit approval. Use schema-2 ignored local profiles and
the [user-operated OCR guide](../user-guide/ocr-validation.md); agents must not access
private datasets/labels. Ground truth only evaluates already generated candidates.

Windows provisioning must use a separate Windows virtual environment, a local
`TEMP`/`TMP` directory under the repository and an approved resolver review for that
platform. Do not copy Linux environments or assume the Linux pin list is sufficient.

## Run and test

The optional [Docker workflow](../user-guide/docker.md) uses the same engine/API/UI
and named local state. Public image/package acquisition needs explicit approval.
Keep production source additions synchronized with the explicit `.dockerignore`
allowlists; run the actual BuildKit context audit and Docker smoke separately from
pytest, configuration validation and browser tests. Do not infer container execution
from `docker compose config` alone.

Linux backend from root:

```bash
PYTHONPATH=src .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Windows PowerShell backend from root:

```powershell
$env:PYTHONPATH = "src"
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In `frontend/`, `npm run dev` serves `http://127.0.0.1:5173` and proxies `/api` to
port 8000. Both services bind loopback. `npm run build` makes static assets; it does
not provide production API hosting. No wildcard CORS is needed for the local proxy.

Python checks from root:

```bash
.venv/bin/python -m pytest
.venv/bin/python -m pytest tests
.venv/bin/python backend/tests/smoke_local.py
TMPDIR="$PWD/.build-tmp" .venv/bin/python -m build --wheel --no-isolation
```

The first command includes backend ASGI tests. The second runs engine tests only;
engine dependency isolation is tested in a separate Python process. Tests generate
files only under `.pytest_tmp/`; pytest can clear that generated directory. Build
outputs, npm/Python caches, lock-install scratch and analysis outputs are ignored.
Do not place user data in scratch directories. Installed-wheel smoke checks must
assert imports come from the wheel installation, not pytest's injected source path.

The local HTTP smoke launches/stops only its repository backend/Vite children on
two freshly reserved ephemeral loopback ports and writes logs under `.build-tmp/`.
It checks child liveness, real health/HTML/proxied catalog responses and never
reuses or stops an existing employee server. Ports still have an OS scheduling race;
strict port/liveness checks make a startup collision fail rather than reuse another
service. Normal development stays on 8000/5173. The Vite proxy optionally accepts
`BAUFORTSCHRITT_API_PORT` (validated integer 1–65535, always 127.0.0.1), used by the
smoke helper. There is no remote target configuration or browser-rendering claim.
A restricted environment may require narrow local-socket approval for this command.

Frontend checks from `frontend/`:

```bash
npm test
npm run typecheck
npm run build
npm run test:e2e -- --list
```

The Playwright specs launch local backend/Vite servers and exercises real REST,
navigation and language persistence when a browser is available. Discovery alone
runs no browser. Browser binaries/system dependencies were not installed by this
task; request separate approval before downloading one into a repository-local
browser directory. Do not use global browser caches or download system packages.
Windows and manual accessibility checks remain outstanding. Report actual executed
results, warnings, failures and blocked checks; never count a mock/discovery result
as end-to-end execution or analysis accuracy.

## Local Git delivery

Inspect status, history, branches and staged diffs before changing state. Main holds
stable tested code and all integrated history. Use short-lived feature branches,
then safe-delete fully merged inactive refs only with current task authorization
and after checking worktree dependencies; preserve every unique commit. Inspect an existing
branch instead of overwriting it. The initial inspection found an unborn main and
staged ignore rules; the baseline was committed before creating the foundation branch.

### Feature integration convention

Start one coherent feature from current verified main; retain meaningful English
Conventional Commits. Review its final diff and execute relevant tests before any
explicitly authorized integration. Use a genuine non-fast-forward merge so the
development phase remains visible after safe branch deletion:

```fish
git switch main
git switch -c feat/excavation-detection

# Only after a separately authorized implementation, commits, review and tests:
git switch main
git merge --no-ff feat/excavation-detection \
  -m "merge: integrate excavation detection"

# Verify merged main before removing its fully merged inactive branch:
git branch -d feat/excavation-detection
```

This example does not authorize or start excavation detection. Future tasks still
need explicit scope/merge authorization. Every subsequent feature starts from the
latest main merge commit, never the previous feature's tip. The feature's first
commit must have that main commit as its parent. At integration, the merge must
have exactly two parents and `git merge-base <merge>^1 <merge>^2` must equal
`<merge>^1`. Merge presence alone does not establish a correct branch topology.
Do not fast-forward feature integrations or squash meaningful feature history.
Do not rewrite history during ordinary development. Use `git merge --no-ff` explicitly;
repository-local `git config --local merge.ff false` supplies the same default.
No global Git configuration, unrelated settings or remotes are changed.

A fast-forward **reference update** to an already reconstructed and verified merge
graph is different: after clean-tree/index and ancestry/content checks, explicitly
authorized `git merge --ff-only` can advance main without removing any merge nodes.
Stop on divergence; never reset/force-update main or rewrite original commits.
Verify the resulting main and tests before safe branch deletion. Deleting the
feature ref retains its merge topology; backup/recovery refs remain local and are
never included in an indiscriminate all-branches/all-tags push.

The original fast-forward deliveries remain truthfully recorded in historical
receipts. The [topology reconstruction](merge-topology.md) documents an exceptional,
explicitly authorized rewrite of unpublished local history: each phase was replayed
on a distinct branch from the preceding reconstructed main merge. Meaningful messages,
authors, author timestamps and application trees were retained; commit hashes changed.
Obsolete topology is retained only in local recovery references, not main's history.

Local Git is explicitly authorized. If the sandbox blocks `.git` writes, request
narrow command approval for `git add`, `git commit` or `git switch`; never change
permissions, create replacement metadata, amend, rewrite history, force push or
merge into main automatically. Do not add/modify remotes or push.

Stage explicitly reviewed file paths. Never use `git add .`. Before each commit:

```bash
git diff --cached --stat
git diff --cached --check
git diff --cached
```

Review candidate/staged contents for data, secrets, private paths and generated
outputs. Keep research scripts and the unchanged research dependency snapshot out
of foundation commits; the hour experiment contains pilot annotations despite no
common credential/private-path markers. Use small English Conventional Commits
for exclusions, requirements, architecture, engine, tests, backend, frontend and
review/workflow documentation. Record actual hashes only after successful commits.
The completion review documents commit subjects; final command output records hashes.

## Review and next work

Cite requirement IDs, explain resulting behavior and include real test evidence.
Update README/changelog, requirements and ADRs with changes. Distinguish implemented
validation from future timestamp/OCR/storage/auth requirements. Preserve uncertainty
and provenance; never infer missing time or substitute a different noon image.

Foundation/inventory/ingestion/recognition history remains intact. Timestamp
validation was reviewed and fast-forwarded from main `f2294bb` to `c3c1765` during
construction-event consolidation. The new feature starts from that verified base.
The [event delivery review](construction-events-review.md) records current checks,
commits, local merges/branch cleanup and audit. Earlier milestone receipts remain
historical. The current task authorizes a reviewed local event merge and safe branch
deletion; future features/merges still need authorization. No remote/push is performed.

The focus is useful construction observations and daily Ist, not further OCR tuning
or mandatory comprehensive dataset storage. Follow the [research roadmap](roadmap.md).
The event CLI and private `configs/events/*.local.toml` require no source changes.
Pillow 13.0.0 was already available and is declared in the optional events extra;
NumPy/OpenCV Headless are reused. No dependency/model/browser download was performed.

The HTTP smoke now generates a tiny actual synthetic event archive, checks the
Vite API proxy, registered evidence and persisted review as well as health/catalog.
Frontend component tests generate real engine results through the project Python
interpreter; a separate live-HTTP jsdom case launches a synthetic loopback backend
and verifies detector-to-API-to-React rendering and persisted review. Restricted sandboxes can block subprocess pipes/threadpool wakeups or
loopback sockets; request narrow command authorization and report actual outcomes.
Browser specs generate a separate synthetic run via `backend.tests.serve_e2e`; a
browser executable remains a separate approved prerequisite. Tests never inspect
private operator profiles or archives. All scratch stays ignored in the workspace.

For user-operated local labeling and policy evaluation in Fedora/Fish, follow the
[OCR and validation guide](../user-guide/ocr-validation.md). On a separately approved
Windows environment, run `.\.venv\Scripts\python.exe -m pytest`, frontend npm checks,
and `.\.venv\Scripts\python.exe backend/tests/smoke_local.py`; validate subprocess
cleanup, path/identifier handling and pinned timezone/DST behavior. Windows commands
are workflow instructions, not executed test evidence.
