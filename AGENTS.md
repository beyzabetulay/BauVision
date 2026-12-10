# Repository instructions

## Workspace and company data

Only inspect and modify `/home/beyza/Projects/Baufortschritt`. Do not inspect other
directories, private workspaces, credentials, or company inputs. Use synthetic
fixtures exclusively. Do not read, upload, copy, transmit or process real videos,
images, IFC models, schedules or confidential project information. Do not use
external APIs, cloud processing, telemetry or external storage. Do not install
system packages, change global Git settings, add remotes or push. Registry access
requires explicit approval; approved project installs/caches must stay in the
workspace. Local Git is authorized: if sandboxed `.git` writes fail, request approval
for the specific Git command without changing permissions or bypassing the sandbox.
Do not request unrestricted filesystem access. If another operation exceeds these
boundaries, stop that operation and report the limitation; continue independent
authorized work.

Preserve experiments and existing user work. Inspect experiment source for private
paths, identifiers, labels and secrets before proposing to track it. Do not stage
pilot annotations or research output merely because a scan found no credentials.
Ignore rules are a safeguard, not a guarantee: review every candidate file.

## Architecture and configuration

Use a modular monorepo and a framework-independent Python engine under
`src/baufortschritt`. The React frontend calls the FastAPI backend through
REST. Backend services coordinate the engine. The engine must not import FastAPI,
React, SQLAlchemy, application code or database-specific implementations.
Keep research in `experiments/`; production must not import it. Add modules only
when they have a defined responsibility. Avoid premature services and job brokers.

Project and camera settings belong in versioned configuration profiles. Commit only
synthetic profiles; use ignored `*.local.toml` for approved local configuration.
No embedded company paths or project-specific ROI coordinates in production code.
Preserve timestamp provenance, uncertainty and exact precision. Never invent dates
or times or silently replace a missing preferred capture. Plan cooperative job
cancellation and progress reporting without tying the engine to an executor.

## Tests and evidence

Use the existing `.venv` and pytest. Run `.venv/bin/python -m pytest` on Linux;
keep generated test files within the workspace (`.pytest_tmp/`). Root pytest includes
backend tests; `pytest tests` runs the engine suite alone. Frontend changes require
`npm test`, `npm run typecheck` and `npm run build` in `frontend/`. Keep browser tests distinct from test
discovery and report missing browsers honestly. Do not download browsers without
approval. Tests must be offline and synthetic, with no installed OCR tools or media required for the
foundation. Cover meaningful invariants, failure cases and dependency boundaries.
Keep unit tests under `tests/unit` and integration tests under `tests/integration`.
Do not install missing dependencies without explicit authorization. Report exact
commands, failures, skipped checks and environmental limitations. Never claim an
unexecuted test passed, invent benchmark evidence or present pilot OCR as production
accuracy. Windows commands and remaining portability checks belong in the workflow.

## Git and review

Inspect branch, status, staged changes and history before modifying Git state.
Use `main` for stable tested code. Completed relevant branches may be integrated
only with current explicit authorization after review and passing checks. Safe-delete
inactive local branches only when their tips are fully reachable from main and no
worktree depends on them; use `git branch -d`, never force deletion. Preserve all
commits and unique work. Future feature branches/merges require task authorization.
Start each coherent feature from current verified main. After meaningful Conventional
Commits, review and relevant tests, integrate with `git merge --no-ff` and an English
`merge: integrate ...` message. Never start the next feature from an old feature tip;
its first commit must descend from the latest main integration. Do not fast-forward
feature integrations or squash meaningful development history. Do not rewrite history
during ordinary development. Verify merged main before safe deletion
of a completed feature branch; its integration boundary remains in the merge graph.
If the named branch exists, inspect it instead of creating a duplicate.
Use Conventional Commits with English messages. Stage explicit reviewed paths;
never use `git add .`. Inspect `git diff --cached` and run
`git diff --cached --check` before committing. Do not amend, rewrite history,
force push, or merge without explicit current user authorization. A safe fast-forward
reference update to already verified integration history is distinct from feature
integration: require explicit authorization, clean tracked/index state, passing checks
and ancestry; use `--ff-only` and stop on divergence. Repository-local `merge.ff=false`
supports the feature convention; do not change global or unrelated Git settings.
Never commit secrets, company data,
generated outputs or the virtual environment. If `.git` is read-only, request only
the necessary local Git command approval. If denied, leave changes uncommitted
and report the limitation; never change filesystem permissions or use another
repository as a workaround.

## Documentation and traceability

Use English for code, identifiers, commits and technical documentation. Plan German
user-facing help. German (`de`, default), English (`en`) and Turkish (`tr`) are
mandatory for every current and future user-facing feature, including accessibility
labels and status/error states. Keep centralized translation-key parity and use the
shared locale-aware date/time/number formatters. Preserve canonical date/hour
selection values when changing locale; never reinterpret civil dates through the
browser timezone or infer capture timestamps from a selection.

Use the shared Light/Dark/System theme provider and semantic CSS tokens. Light is
the new-user default. Persist locale/theme preferences, follow OS/browser changes
in System mode, and keep header/Settings controls synchronized. Do not fork complete
stylesheets or reset project/camera/date/hour intent when preferences change.
Link changes and tests
to stable requirement IDs in `docs/requirements`. Do not renumber or recycle IDs;
mark superseded requirements explicitly. Keep README, changelog, architecture and
ADRs consistent with actual implementation. Unconfirmed decisions are Proposed.
Implementation plans and proposed acceptance targets are not proof of completion.

Work in small reviewable steps and follow the current user's authorized milestones.
The primary objective is useful construction observations, an evidence-linked event
diary and a daily observed timeline, eventually compared with Primavera Soll.
OCR/validation are supporting infrastructure; no further calibration campaign or
comprehensive dataset redesign is implied. A roadmap is not authorization.
Only the configured crane-mast detector is automatic today; other event categories
are explicitly manual or future research, never fake automated results.
Default operation stays synthetic. Explicit operator TOML may authorize private
existing-image roots for user-operated loopback-only analysis/evidence; this never
expands agent access. No browser filesystem paths, anonymous network service,
cloud processing or model downloads. Authentication/project authorization precede
real multi-user deployment. Do not infer completion percentages or metric volumes.
Preserve reviewed day-only dates and optional reliable hour/exact evidence; never
infer capture dates from PTS/ordinal/FPS or invent midnight. Hour buckets are not
exact instants. UNKNOWN is not ABSENT, repeat frames are not independent support,
appearance intervals are not activity durations, and original automatic observations
survive human verification/correction/rejection. Only explicit manual activity bounds
form duration bars. Use reviewed visibility for negative mast evidence; brightness
alone is insufficient. New detectors require research and separate authorization.

Treat the comparison page as a controlled UI scaffold until dataset retrieval is
implemented. Hour options are unverified reference slots; empty image placeholders
and an unknown dataset period do not prove missing captures. Keep user-supplied
manual acceptance separate from independently executed automated test evidence.

Source inventory receives caller-authorized local roots and validated camera-profile
associations. Development/tests still use only repository-local synthetic files;
runtime support for external authorized paths does not expand agent access. Keep
content hashes, registration IDs and private locations separate. Use the shared
identifier validator, bounded reads, before/after consistency checks and sanitized
error codes. ffprobe must use local protocols, argument arrays, timeouts and disabled
stream-info decoding heuristics. Inventory archives remain hash-only; the construction-event adapter reads explicitly authorized existing PNG/JPEG directories and CSV indexes, not compressed archive extraction.
No raw filenames/absolute source paths in public records/general logs.

Video ingestion uses the optional reviewed PyAV dependency through SequentialDecoder;
do not pair independent pixel and timing streams or assume OpenCV positions are exact.
Preserve every emitted frame, rational media PTS/time base and one-based presentation
ordinal. Media PTS is never camera capture time. RGB buffers are owned immutable bytes;
keep processing streaming and enforce meaningful limits without claiming a native
sandbox or hard interruption of C calls. Check registered-source integrity before and
after completed runs, preserve provisional/partial result semantics, and clean up on
failure/cancellation. Diagnostic exports are opt-in, ordinal-based and exclusive;
never commit generated media. Future application messages require DE/EN/TR and shared
themes. Decoder and consumer time budgets are distinct; expensive synchronous OCR
must not inherit a default overall decoder timeout. Overall deadlines are explicit.

Recognition requires schema-2 camera profiles; schema 1 remains valid without OCR
and retains its canonical profile hashes. Only whole-hour precision/cadence is supported by OCR recognition/validation;
construction observations separately retain day-only or reliable supplied exact time. Date/hour/optional weekday evidence remains independent; never pad a single
hour digit, infer date from PTS or insert missing minutes/seconds. Preserve raw TSV/text,
normalization, every attempt/conflict, ROI/strategy/tool/profile/frame provenance and
unverified candidate status. PSM agreement/confidence is not independent validation.
Use the existing OpenCV Headless variant through the optional OCR extra, immutable
small crops and bounded local Tesseract pipes. Do not add a duplicate OpenCV install.
Ground truth is evaluation-only and must never reach candidate generation. Private
validation is user-operated; do not request/access their files/labels/paths. Reports
are sensitive local diagnostics, not tracked data or production accuracy. Timestamp validation has been integrated after review. Do not start another OCR,
detector or dataset-storage feature without explicit authorization.
Validation is review-first; provisional consistency acceptance is not independently
verified OCR accuracy. Preserve decision/correction history, pinned IANA ambiguity
and bounded explicitly ordered temporal context. No runtime ground-truth inputs.

## Local event workflow

Use `python -m baufortschritt.events.cli` with existing authorized images, separate
reviewed operational date mappings and ignored `configs/events/*.local.toml`.
Evaluation labels are not automatic operational verification. Keep result/cache/
diagnostic files ignored and local; preserve archive masters. Atomic exclusive
snapshots and append-only review revisions do not establish production durability
or authenticated reviewer identity. Report actual requested/processed/execution/
cache/skipped counts and duration, never accuracy without independent truth.
All five legacy research originals remain unchanged and exactly excluded locally;
see `docs/research/legacy-artifacts.md`. Never broadly ignore source directories.
After a current user-authorized final merge, verify main, then safe-delete only fully
merged inactive branches. No push, remote changes or new feature after delivery.
