# Source inventory delivery and foundation merge receipt

> Historical milestone receipt. Branch/status statements describe that delivery.
> Current integration and safe branch cleanup are recorded in [construction-event review](construction-events-review.md).

Historical delivery snapshot at `c4b5f57`, before source-inventory closure. Its
then-unmerged/next-branch statements are historical; see the independent
[closure review](source-inventory-closure.md) and [video delivery](video-ingestion-review.md)
for the subsequent authorized merge and current scope.

## Foundation closure

The user accepted the general layout, dark theme and observed calendar scaffold.
That is user-supplied manual baseline evidence, separate from automated verification
of the final icon/palette/date-hint changes. The [closure record](foundation-closure.md)
contains the executed pre-merge gates and browser/Windows limitations.

New foundation commits:

- `e58043e` — fix(frontend): use accessible theme icons and locale date hints
- `0326a99` — style(frontend): refine dark theme with neutral charcoal palette
- `d27f11f` — docs: record final foundation acceptance and merge gates

Before merging, tracked/index state was clean, intended changes were committed,
staged confidentiality checks passed, five pre-existing untracked files were
preserved and main was verified as an ancestor. Required executable gates passed.
Under explicit user authorization these commands completed successfully:

```bash
git switch main
git merge --ff-only chore/project-foundation
git switch -c feat/source-inventory
```

The merge reported **Fast-forward**, from main `207835e` to
`d27f11f5a5e1d588334fd2a06878c9b784e5b7a7`. Main and the retained foundation
branch remain at that commit. The source feature was created from that updated
main, not from an outdated branch. Source inventory is not merged. No history was
rewritten; no remotes, pushes or release tags were added.

## Implemented source scope and files

The [source specification](../architecture/source-inventory.md) defines implemented
contracts and limits. FR-INV-001–003 add metadata-only acceptance criteria without
renumbering previous requirements. FR-ING-001/002/003 remain partial: no decoded
frame or archive-member accounting exists yet.

Created engine files:

- `src/baufortschritt/core/identifiers.py`: shared portable identifier validation.
- `src/baufortschritt/ingestion/__init__.py`: public engine entry points.
- `ingestion/models.py`: frozen source/content/file/profile/provenance values.
- `ingestion/errors.py`: sanitized classified errors.
- `ingestion/fingerprint.py`: bounded read-only hashing and authorized root checks.
- `ingestion/ffprobe.py`: injected configurable local JSON metadata adapter.
- `ingestion/inventory.py`: atomic process-local registration workflow.

Changed `src/baufortschritt/core/config.py` to reuse the existing identifier
invariants. Created `tests/unit/ingestion/conftest.py`, `test_fingerprint.py`,
`test_ffprobe.py`, `test_inventory.py` and `tests/integration/test_source_inventory.py`.
Updated `backend/tests/smoke_local.py` and `frontend/vite.config.ts` to isolate the
smoke helper's own loopback child servers without changing normal development ports.

Updated README, CHANGELOG, AGENTS, system architecture, ADR-003 implementation note,
functional/non-functional requirements, roadmap and development workflow. Created
the source specification and this review. Permanent storage ADR-003 remains Proposed;
no accepted architecture decision was silently replaced.
NFR-FILE-001 now distinguishes untrusted absolute upload/member names from explicitly
authorized engine runtime references; accepting the latter does not authorize an API
to accept arbitrary paths or expand this development workspace.

Registration IDs are independent of content hashes and private locations. Equal
bytes may belong to separate project/camera/profile/location registrations; unchanged
retries reuse records, explicit conflicting IDs fail, and duplicate references only
include the same project's registrations. Camera profiles use canonical effective
configuration hashes. Audit time is registration time, never inferred capture time.

Metadata retains optional container/codec/geometry, selected stream identity,
Fraction rates, Decimal stream/container durations, reported size, declared frame
count and tool version. Unknowns remain unknown, counts are never estimated and
no decoding verifies container declarations. A default non-cover video stream is
preferred, then lowest numeric index. Errors classify association/path/type failures,
mutation, tool absence/exit/timeout, malformed metadata, no video and ID conflicts.

## Executed evidence

All commands ran locally, without dependency downloads. Final commands/results:

| Command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` | 155 passed in 1.61s; no skips, including backend and architecture isolation |
| `npm test` in `frontend/` | 36 passed across six files; 2.83s |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed; 48 modules, Vite 978ms |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed with narrowly approved loopback socket access; own health, Vite HTML and proxied synthetic catalog |
| `TMPDIR=/home/beyza/Projects/Baufortschritt/.build-tmp .venv/bin/python -m build --wheel --no-isolation` | Passed; engine wheel includes ingestion modules |
| `.venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --target .build-tmp/inventory-wheel dist/baufortschritt-0.1.0-py3-none-any.whl` with repository-local TMPDIR | Passed, offline local-wheel installation |
| `.venv/bin/python -I -B -` with repository-local target and synthetic archive registration assertions | Passed; import origin confirmed inside installed-wheel target |

The Python total includes 87 new cases: 84 unit cases and three integration cases.
Two native cases generated six-frame MP4/MPEG-4 and WebM/VP9 fixtures inside ignored
repository scratch, inspected with already-installed FFmpeg/ffprobe 9.0.2 and verified
unchanged payloads. The third blocks web/ORM/CV/OCR/research imports and native
execution while registering synthetic archive bytes in an isolated Python process.

An initial run failed one native MP4 case (83 passed, one failed): header-only
ffprobe reports zero unresolved geometry. Parsing now maps those sentinels to None;
decoding was not enabled to obtain dimensions. Later additions and the fix produce
the final 155 passing total above. A numeric expansion guard also rejects extreme
JSON rate exponents before constructing Fraction integers. A wheel-install invocation initially placed
`--no-index` before `install`, which pip rejected; the corrected offline command
above passed, and the same ordering error in the development guide was corrected.

The sandbox initially denied smoke listening (EPERM). A narrowly approved repeat
passed before merging. A later repeat exposed fixed-port proxy contamination with
a non-JSON response. The helper now reserves distinct ephemeral ports, checks child
liveness/strict binding, and terminates only its own children. The corrected final
repeat passed. There remains a small release/bind race: collisions fail rather than
authorize stopping another process. This HTTP smoke is not browser rendering proof.

No repository-local Playwright browser is available, and no browser installation
was approved. Actual browser execution is skipped, not passed; prior spec discovery
does not change that status. Windows execution, native calendar appearance and full
manual visual/accessibility verification remain unverified.

## Security and remaining limits

Only repository-local synthetic payloads were inspected. No real company media,
IFC, schedules or private directories were accessed. No external API, processing,
storage, telemetry, registry access or system package installation was used. Source
records/errors omit paths and filenames; private local references stay internal.
SHA-256 uses bounded reads before/after probing; observed inconsistent files are
never published. Tests cover lexical/symlink escapes, unreadability, mutation,
malformed responses, concurrency and independent project/camera associations.

The registry is process-local, not persistence or authentication. Archive contents
remain unparsed/unvalidated. Caller authorization, approved runtime roots and native
tool provisioning/isolation remain application/IT responsibilities. Header metadata
can be incomplete; native response limits apply after capture and are not RAM quotas.
Hash/stat checks are not a hostile-writer filesystem snapshot, and locations must
be revalidated before future decoding. No runtime/performance or production-readiness
claim is made. There is no new source-management API, CLI or frontend feature.

The original untracked `requirements.txt` and these four scripts remain untracked,
byte-preserved and excluded from delivery:

- `experiments/02_image_quality/create_validation_sheet.py`
- `experiments/02_image_quality/ocr_benchmark.py`
- `experiments/02_image_quality/ocr_hour_benchmark.py`
- `experiments/02_image_quality/ocr_split_benchmark.py`

The final repository-local audit (`.venv/bin/python .build-tmp/final_audit.py`)
passed for 101 maintained files, 94 unique requirement definitions and 50 local
Markdown links, secret markers, output tracking and ignore probes. All five preserved
file hashes match their starting values. The audit helper is ignored verification
scratch, not a delivered application module. Staged diffs are reviewed separately
before every explicit-path commit.

## Next separately authorized step

Recommend `feat/video-ingestion` after inventory review and a separately authorized
merge. Scope: sequential local video-frame decoding; source fingerprint revalidation;
selected stream identity, every frame ordinal and rational PTS/time base; complete
decode/error/unknown-coverage accounting; progress, cancellation and safe retries.
Preserve provenance and every source capture without nominal-FPS sampling or silent
duplicate suppression. Media PTS is not a capture timestamp. No OCR, permanent
dataset, image comparison or progress estimation belongs in that step by default.
The branch has not been started.

## Review classification

| Severity | Finding | Disposition |
| --- | --- | --- |
| Medium | Fixed-port smoke could observe a different local service | Corrected: own ephemeral child ports, strict binding and liveness checks; HTTP repeat passed |
| Medium | Header-only native zero geometry was treated as invalid | Corrected: explicit unknown dimensions, verified with synthetic MP4/WebM |
| Medium | Small JSON exponent could allocate an enormous Fraction | Corrected: bounded exponent validation and regression case |
| Low | Offline pip command placed an install option before the subcommand | Corrected documentation and successful offline wheel installation |
| Informational | Browser/Windows/manual accessibility not executed | Future validation, not reported as passed |
| Informational | Persistence, authentication, immutable sources and native resource sandbox | Future release requirements, not implemented inventory capabilities |

No unresolved Critical or High defect was identified in this scoped review. This
classification does not certify production security or replace the operational gates.
