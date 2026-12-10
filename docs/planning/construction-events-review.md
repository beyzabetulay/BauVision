# Construction-event delivery and repository review

This receipt records executed synthetic evidence and separates operational/research
limitations from implementation. Traceability: FR-EVT-001–009, FE-EVT-001–004,
partial FR-ANA-001/004/005/006 and FR-INT-003, NFR-MNT/FILE/ERR/AUD/I18N/UX/EXT.
No company media, private profiles/labels, schedules or experimental output was read.

## Repository inspection and initial consolidation

Initial checked-out branch: `main`, commit
`f2294bb016b0a44149f1aa7baf705f92c0362b00`. Tracked tree/index were clean.
Five original research/dependency files were untracked. Six local branches existed:
main plus foundation, inventory, video, recognition and validation feature refs.
No dataset-storage branch or additional unique work existed.

Foundation `d27f11f`, inventory `06fb305`, video `0e314cb` and recognition `f2294bb`
were already reachable from main. Timestamp validation `c3c1765` contained ten unique
completed commits. Reviewed contracts/calendar/evidence/policy, DST slots, manual
history, temporal context, streaming/cancellation and benchmark label isolation.
It is relevant supporting infrastructure; no redesign/OCR tuning was needed.

Initial main: `.venv/bin/python -m pytest` → 291 passed in 29.02s.
Validation branch: same command → 371 passed in 34.10s; frontend 36 passed;
`npm run typecheck`, `npm run build`, local HTTP smoke passed. After confirming
ancestry/clean tracked/index and source review, authorized local
`git switch main` / `git merge --ff-only feat/timestamp-validation` advanced main to
`c3c176560cd675ff609ea3e9230e1dd7e5084df0`, with no conflicts or lost commits.
`feat/construction-events` was created at that exact updated main base.

## Implementation and review findings

- Separate reviewed operational date index from generic evaluation labels; adoption
  requires an explicit flag/reference. Date-only analysis bypasses OCR, preserves
  optional reliable hour/exact offsets/minutes/seconds and unknown DST hour labels.
- Actual normalized-ROI RGB→HSV red segmentation, density and height-band features.
  Brightness/contrast alone do not prove visibility. Explicit per-image visibility
  review is required for a weak negative to become an ABSENT candidate.
- Candidate first-visible interval retains unknowns, absent/positive bounds,
  distinct capture support and gaps/conflicts. It never certifies installation,
  completion/removal or an overall progress percentage. Every automatic event is
  review-required, including insufficient persistence.
- Repeated encoded bytes/groups do not add support. Compatible missing-hour evidence
  does not falsely conflict with a known hour for the same reviewed capture.
  Unordered earlier positives prevent a false bounded appearance interval.
- Sequential sampling/refinement, bounded metadata/images, material-input cache,
  immutable exclusive local snapshots and append-only optimistic reviews. No image
  copy, video extraction, model download, database or job broker.
- Review fixed observation IDs initially missing image-content binding; they now
  include image/index fingerprints and result semantics. Unexpected detector/cache
  exceptions and progress failures preserve sanitized explicit partial accounting.
- Rejection clears the current confirmed day without erasing earlier human history.
  Malformed review files are classified. Scoped image reads recheck actual content.
- Backend loopback peer/Host/Origin checks, write header/body limit and explicit
  archive/source/project/camera/zone bindings. No browser path chooses a file.
- Bautagebuch/daily Ist/ISO-week overview use actual API data, provenance, image
  evidence and manual review. Language/theme/comparison intent is preserved. Late
  review responses are discarded after a scope/run change. Valid calendar-edge
  navigation is bounded instead of overflowing browser date formatting.

## Verification before feature integration

| Command | Executed result |
| --- | --- |
| `.venv/bin/python -m pytest` | 443 passed in 35.61s; full engine/backend suite, no skips |
| `npm test` in `frontend/` | 50 passed in 5.52s; component/client/preferences/theme/live-HTTP suite |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed; 53 modules, no new frontend dependencies |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed: real synthetic pipeline, isolated backend/Vite HTTP/proxy, catalog, events, image evidence and persisted review |
| `fish --no-config .build-tmp/events-delivery/synthetic-workflow.fish` | Passed actual demo, all-image cache rerun, selected diagnostics, manual record and explicit verification |
| `fish --no-config --no-execute .build-tmp/events-delivery/guide-syntax.fish` | README/operator Fish block syntax passed; private interactive workflow was not executed |

The local helper scripts/reports above remain ignored, not application dependencies.
The tracked user guide gives the complete executable command sequence independently.
Current verified runtimes: Python 3.12.16, Node 24.22.3, Fish 4.6.0 on Linux.

`frontend/tests/events-http.test.tsx` executes the complete actual synthetic
engine → persistence → loopback FastAPI → React/jsdom flow, fetches image bytes,
submits a review and verifies a persisted milestone with original interval/history.
This is actual HTTP/DOM integration, not a stubbed result or Chromium execution.
Other component tests independently use real generated engine output and real
persisted manual responses. HTTP smoke separately verifies Vite proxy wiring.
Native existing synthetic PyAV/Tesseract tests ran in the full Python suite.

Packaging commands executed offline (own wheel only, no dependency installation):

```fish
mkdir -p .build-tmp/events-delivery/package-tmp .build-tmp/events-delivery/wheels-final
env TMPDIR="$PWD/.build-tmp/events-delivery/package-tmp" .venv/bin/python -m build \
  --wheel --no-isolation --outdir .build-tmp/events-delivery/wheels-final
env TMPDIR="$PWD/.build-tmp/events-delivery/package-tmp" .venv/bin/python -m pip \
  --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --no-compile \
  --target .build-tmp/events-delivery/installed-final \
  .build-tmp/events-delivery/wheels-final/baufortschritt-0.1.0-py3-none-any.whl
.venv/bin/python -I -B .build-tmp/events-delivery/verify-wheel-final.py
```

All passed. The installed-wheel check asserted installed import origin, optional
`events` metadata, actual synthetic pipeline/persisted results, day-only precision,
Berlin DST ambiguity and no application/ORM/experiment imports. Base dependency
isolation also passed with native/application libraries blocked. Wheel does not
include backend/frontend, private configuration, images or results.

### Failures found and resolved / environment limitations

- Sandbox denied `.git/index.lock`; narrowly scoped local Git approvals were used.
  No permission changes, metadata workaround, history rewrite or substitute repo.
- Sandbox denied smoke sockets and stalled synchronous ASGI threadpool wakeups;
  bounded approved local reruns passed. Node's synthetic fixture subprocess was
  denied EPERM inside the sandbox and passed with narrow test-command approval.
- Early frontend wiring omitted typed EN/TR event fields: parity/typecheck failed,
  then passed after correction. A date-input typing assumption was replaced by a
  meaningful native date-change event. One malformed-revision test fixture had a
  syntax error; corrected and affected tests rerun successfully.
- Full pytest discovery found identical temporal-test basenames across events and
  timestamp validation. Renamed the event module; full discovery/execution
  then passed (443 tests after the final public-contract regression was added) without changing existing tests or deleting caches/user files.
- Browser command from `frontend/`:
  `env PLAYWRIGHT_BROWSERS_PATH=<workspace>/.playwright-browsers npm run test:e2e`.
  Initial sandbox server bind failed. Approved rerun started both synthetic servers,
  then **both browser specs failed before execution** because the workspace Chromium
  headless executable was missing. No browser was downloaded. No browser pass is
  claimed; incidental Node color-environment warnings were nonfatal.
- The final public-detector adapter regression initially compared tuple parameters
  directly with persisted JSON lists (1 failed, 442 passed). Corrected it to compare
  canonical digests; the corrected complete suite passed 443. The earlier commit
  and explicit correction are retained; history was not amended and no failing
  gate was merged.
- No Windows runtime, real-data evaluation, additional OCR language provisioning,
  manual accessibility review or production resource/security/recovery validation.

## Measured synthetic workflow

Fish-run demonstration: 7 requested/processed images, 5 actual detector executions,
2 cache hits, 0 skipped; 1 candidate, 6 observed days, 3 independent positive supports.
Pre-publication elapsed time 0.08546s; mean detector duration 0.002540s.
Identical second run: 7 cache hits, 0 executions, 0 skipped; elapsed 0.01143s.
These are small single-machine synthetic measurements, not general throughput,
16 GB capacity certification, speedup guarantee or detector accuracy.

Selected diagnostics: 3 PNGs, 13,107 encoded-image bytes; 15,427 bytes including
features/provenance JSON. Generated synthetic master images: 39,747 bytes. The local
result store after two runs plus two audit revisions: 39,776 bytes. Reopening API/UI
results does not run detection. Masters were unchanged by diagnostics/reviews.

## Traceability and changed areas

| Requirement | Code and meaningful evidence |
| --- | --- |
| FR-EVT-001/002 | `events/models.py`, `detector.py`, `detectors/crane.py`; pixel/ROI/channel/threshold/visibility/time tests |
| FR-EVT-003 | `archive.py`, `cli.py`; exact frame/PTS/date provenance, safe references, subset adoption and no-hour tests |
| FR-EVT-004/005 | `temporal.py`, `aggregation.py`; repeats, capture groups, unknown/unordered dates, gaps/conflicts, daily counts and expected-only missing tests |
| FR-EVT-006/008 | `pipeline.py`, `storage.py`; actual cache invalidation/reuse, exclusive writes, corruption/failure, cancellation and immutable review history |
| FR-EVT-007, FE-EVT | Backend config/services/routes, typed frontend REST client, EventPage/DailyGantt, shared locale/theme shell; scope/traversal/local-access/API/component tests |
| FR-EVT-009 | Real generated `demo.py`, CLI second-process persistence, live HTTP React test and backend/Vite smoke; distinct blocked browser specs |

Docs changed: README, changelog, AGENTS, system/camera/storage/timestamp boundaries,
functional/frontend/non-functional requirements, ADR-003/004/007/010 amendments,
ADR-011/index, roadmap/workflow, construction research/legacy review and operator/
German-help guides. Original requirement IDs remain; 9 FR-EVT and 4 FE-EVT IDs added.
Only already installed Pillow was newly declared; NumPy/OpenCV Headless reused.
No registry, model, system package or external API/storage access occurred.

## Local Git and pre-push review

Feature commits and final integration/audit outcomes are recorded in the final
section after local main verification. No push, trial push, authentication, remote
change, tag, destructive cleanup or history rewriting is authorized/performed.
All five local originals are treated as described in
[legacy-artifacts](../research/legacy-artifacts.md), unchanged and exactly excluded.
Initial local remote inspection found **no configured remote**. Publication still
requires user/company approval; no open-source license was invented.

Independent review/usefulness evaluation, browser/Windows execution, authenticated
multi-user authorization, backup/recovery and hard native resource isolation remain
open. Future detectors, IFC/P6, dataset redesign, retrieval/comparison and production
deployment were not started. The next step is research, not another automatic branch.


## Final main integration and local cleanup

Authorized `git switch main` and `git merge --ff-only feat/construction-events`
advanced main from `c3c176560cd675ff609ea3e9230e1dd7e5084df0` to
`fbc69913f90cd4f8f9aec53a3c79293aa6b9d2c0` without conflicts. Clean tracked/index,
ancestry, full regression, documentation, source review and history audit gates
passed before the merge. The feature base is exactly the consolidated validation
main above; no unique work was discarded.

Final regression **executed from merged main**:

| Command | Main result |
| --- | --- |
| `.venv/bin/python -m pytest` | **443 passed in 36.54s**, no skips |
| `npm test` in `frontend/` | **50 passed in 5.69s**, eight files, including actual live HTTP/DOM integration |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed; 53 modules, 285.93 kB JS and 14.38 kB CSS before compression |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed real synthetic pipeline, isolated Vite proxy/API/evidence and persisted review |

Browser launch remained unavailable as reported above, not rerun or counted as a
pass. The final wheel verification also passed after the public-detector correction.
No code changed after these final main checks; this closing documentation-only
receipt commit follows the tested feature integration.

`git branch --merged main` contained every local development tip; `git branch
--no-merged main` was empty. `git worktree list --porcelain` showed one worktree on
main. Only then, authorized safe `git branch -d` deleted:

| Redundant local ref | Preserved tip in main |
| --- | --- |
| `chore/project-foundation` | `d27f11f` |
| `feat/source-inventory` | `06fb305` |
| `feat/video-ingestion` | `0e314cb` |
| `feat/timestamp-recognition` | `f2294bb` |
| `feat/timestamp-validation` | `c3c1765` |
| `feat/construction-events` | `fbc6991` |

Only main remains; no unmerged branch or dependent worktree. No force deletion,
remote branch deletion, amendment or history rewrite. All original commits remain
reachable. Actual new feature commits (chronological):

```text
4e7f567 feat(events): define observations and configurable classical crane detection
4581bf2 feat(events): derive daily summaries and conservative appearance intervals
34e3d2a feat(events): persist cached archive analyses and explicit operator reviews
35d42cc feat(backend): expose scoped local events evidence and append-only reviews
eca6976 fix(events): preserve workflow labels precision and partial failure accounting
45e5c0a feat(frontend): add construction diary and daily observed Gantt
fe441b7 test(events): verify live HTTP rendering and isolate temporal test discovery
12e5559 fix(events): honor public detector contracts and bound timeline calendar edges
f7401c1 test(events): compare persisted detector parameters canonically
fbc6991 docs: document construction events operator workflow and project direction
```

This receipt's closing commit adds only documentation. Its actual hash is available
with `git log -1 --oneline` and is reported in the final delivery message. The final
checked-out branch is main; tracked working tree/index and porcelain untracked
status are clean after committing this receipt. Ignored development dependencies,
synthetic outputs and the five exactly excluded research originals remain physically
present. No broad cleanup was performed.

## Pre-push audit scope and outcome

Repository-local review covered 191 maintained candidate/tracked files, all 400
reachable historical blobs at feature integration (plus this final receipt blob),
commit-message credential markers, generated/private path classes and binary/size
checks. Largest reachable file: 107,721 bytes. All maintained content is text; no
tracked company media, actual event records, private profiles/annotations, `.env`,
credentials, dependency directories, generated datasets or build output was found.
The mandated development-workspace instruction path is distinguished from company
input paths. Matching secret values are never printed. This is a bounded local
review, not proof that every arbitrary secret/ownership concern is detectable.

All 112 original stable requirement IDs remain; 13 new IDs give 125 total. Relative
Markdown link checks passed (117 checked before this final receipt). Eleven ignore
probes cover private profiles, results/labels, media, dependencies/builds and `.env`.
All five original hashes still match and none is tracked or present in reachable
history. Local exclusions are narrow and documented in the legacy-artifact review.
README contains no company data, private input paths, credentials, invented license,
production-readiness or field accuracy claims. Dependency declarations reuse the
installed stack and are consistent with optional events packaging.

No local remote is configured, and no remote URL/credential, network authentication,
trial push or real push was used. The repository is ready for user/company review of
an approved destination; public distribution is **not authorized by this audit**.
No identified tracked-content/history publication blocker remains. Browser/Windows,
field accuracy/usefulness, authenticated deployment and company licensing/ownership
approval remain separate gates. The user should inspect status/history and push
only reviewed main after destination/company approval, never all branches/tags.
