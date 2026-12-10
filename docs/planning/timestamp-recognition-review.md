# Timestamp recognition delivery review

> Historical milestone receipt. Branch/status statements describe that delivery.
> Current integration and safe branch cleanup are recorded in [construction-event review](construction-events-review.md).

Historical recognition delivery evidence follows; the authorized closure and merge
receipt on 2026-12-10 is recorded below and in
[timestamp validation review](timestamp-validation-review.md). Recognition is now
merged at `f2294bb`; earlier unmerged/next-scope statements describe the prior delivery.

## Video review, correction and merge receipt

Starting state matched branch `feat/video-ingestion` / `f01fb3b`, main `06fb305`,
six commits ahead and clean tracked/index state. Review found a Medium issue: the
default 300-second overall limit charged synchronous consumer work against decoding.
Commit `0e314cb fix(ingestion): separate decoder and consumer time budgets` retains
decoder/byte protections, makes overall deadlines explicit and adds separate decoder/
consumer/overall durations. Regressions cover slow consumers and both time budgets.

Before merging, 202 Python tests, 36 frontend tests, TypeScript, build and HTTP smoke
passed independently. Reviewed confidentiality, clean tracked/index state and main
ancestry; five original untracked files remained preserved. The authorized commands:

```bash
git switch main
git merge --ff-only feat/video-ingestion
git switch -c feat/timestamp-recognition
```

Git reported **Fast-forward**, main `06fb305` →
`0e314cbfeb5ab02e4045d4466be5c035ae7fe54a`. HEAD/main/video-ingestion resolved to
that exact commit before implementation. Completed branches remain available.
Recognition is unmerged. No push, remote change, rewrite or release tag.

## Implemented files and scope

Created core/ocr_config.py, synthetic-ocr.toml and timestamps modules: models,
roi, preprocessing, tesseract, recognition, evidence, benchmark and package exports.
Updated core/config.py, CameraProfileReference canonicalization, classified errors
and typed consumer cancellation. Schema-1 hashes/loaders remain compatible; OCR
requires explicit schema 2 with supported whole-hour precision/cadence.

Created five files under tests/unit/timestamps and native
tests/integration/test_timestamp_recognition.py; extended ingestion cancellation tests.
Updated pyproject/development pins for already-installed NumPy 2.5.5 and OpenCV
Headless 5.1.0.95. No dependency download, duplicate OpenCV, system package or new
frontend/backend endpoint. Existing local Tesseract 5.5.5 provides only English data.

New documents: camera-profile and recognition specifications, user-operated OCR guide,
proposed ADR-009 and this review. Updated README, CHANGELOG, AGENTS, system architecture,
ADR index/ADR-006 implementation note, requirements, research summary and roadmap/workflow.
Added FR-OCR-001–005 without renumbering prior IDs. All application-facing future
features still require DE/EN/TR and Light/Dark/System compatibility.

Recognition preserves independent date/hour/optional weekday evidence with complete
frame/profile/ROI/strategy/tool provenance, raw TSV/text/confidence, normalized text,
parsed candidates, errors/conflicts and partial state. Candidates remain unverified.
No exact camera timestamp, missing minute/second, sequence correction or storage
publication is inferred. Primary/fallback collects at least two attempts despite a
valid primary; exhaustive mode is explicit and bounded by configured budgets.

Final review retains original dimensions/rotation in standalone evidence and prevents
per-frame success from reporting whole-stream completion: consumer progress remains
running until the outer ingestion run establishes EOF. Failed attempts also retain
engine identity/version when already available. Regression assertions cover these contracts.

## Executed final evidence

| Exact command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` | 290 passed in 28.69s, no skips/warnings |
| `npm test` in `frontend/` | 36 passed, six files, 3.13s |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed; 48 modules, Vite 1.03s |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed with scoped temporary loopback approval |
| `TMPDIR=/home/beyza/Projects/Baufortschritt/.build-tmp .venv/bin/python -m build --wheel --no-isolation` | Passed |
| `TMPDIR=/home/beyza/Projects/Baufortschritt/.build-tmp .venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --upgrade --target .build-tmp/ocr-wheel dist/baufortschritt-0.1.0-py3-none-any.whl` | Passed, no registry |
| `.venv/bin/python -I -B .build-tmp/verify_ocr_wheel.py` | Passed: installed-wheel origin/OCR-extra metadata, actual local Tesseract and synthetic benchmark |

The 88 added cases after the 202-test merge gate include seven new integration cases:
three independently rendered light/mid/gradient overlays; a dark valid-but-wrong
evidence/recovery case; actual benchmark CLI/exclusive outputs; isolated imports
with image/video/web/ORM/OCR wrappers blocked; and sequential synthetic WebM decoding
through RecognitionConsumer with two frame ordinals and exact PTS preserved.
Unit cases cover schema/settings/legacy hashes, geometry/RGB conversion, all five
preprocessing methods/limits, strict hour/date parsing, independent weekday evidence,
raw preservation/conflicts, primary/fallback/exhaustive budgets, progress/cancellation,
subprocess success/errors/language/encoding/malformed TSV/confidence, real local child
timeout/output overflow/cancellation cleanup, benchmark label isolation/denominators,
path rejection and CLI error privacy.

An initial dark-native assertion expecting hour 12 failed: PSM 8 and 13 both produced
22, a syntactically valid wrong candidate. The engine did not verify it. The fixture
now explicitly tests unverified evidence and a configured exhaustive grayscale/PSM-7
alternative that recovers 12 and exposes the conflict. This records an OCR limitation,
not an algorithm repair or deletion of failure evidence. It does not establish real
company accuracy. A standalone probe initially lacked PYTHONPATH; rerunning with
`PYTHONPATH=src` succeeded. No required check remains failed.

Browser execution, Windows, other OCR language data, independent company multi-month/
nighttime reliability, production native isolation and final timestamp validation
were not executed/implemented and are not reported as passed.

## Security and remaining limits

Only authorized workspace files and synthetic fixtures were accessed. Real camera
media, private directories, company schedules/IFC and confidential project information
were not read, processed or transmitted. Research scripts and original requirements.txt
remain byte-preserved/untracked; no pilot annotation was copied into fixtures.
Repository-local audit `.venv/bin/python .build-tmp/final_audit.py` passed for
135 maintained files, 104 unique requirement definitions and 79 local Markdown links,
secret markers, ignore probes and generated-output tracking. All five preserved
file hashes match their starting values. The audit helper remains ignored scratch;
staged diffs are reviewed separately before each explicit-path local commit.
Native OCR uses memory PNG, argument arrays and bounded drained pipes, with no cloud,
external storage, telemetry or permanent temporary images. Errors omit source paths,
native stderr, arguments and raw OCR payloads. Raw evidence reports themselves can
be confidential and must stay local/company-controlled.

One native child at a time, capped crops/processed pixels/attempts/output, timeout and
cooperative frame/consumer cancellation avoid unbounded image queues. OpenCV/native
allocations, hostile child descendants and decoder calls are not hard process quotas
or arbitrary-untrusted-media safety guarantees. Benchmark CSV/images have explicit
size/count limits; input decode limits are partly post-decode. Failed/interrupted
diagnostics can remain partial; no rollback/publication guarantee is claimed.

The [User-operated independent OCR validation](../user-guide/ocr-validation.md)
guide explains exact private-path commands and CSV labels without agent access.
Ground truth is used only after generation; changed-label tests preserve identical
OCR calls/candidates. Exact-match counts, wrong valid candidates, per-frame recovery
and trusted-label slot recovery are separate; automatic_selection_policy/accuracy
is not implemented. The original 19/19 pilot has only 12 unique hours from one day,
correlated PSMs and incomplete independent lighting/date validation.

Next suggested scope: `feat/timestamp-validation` after review and separate approval.
Define evidence/ambiguity, cross-field/zone/DST/sequence and manual-review contracts
without inventing missing capture times, silently correcting candidates or publishing
a permanent dataset. It has not been started; recognition remains unmerged.

## Authorized closure review — 2026-12-10

Reverified starting HEAD 6b4caa6, main 0e314cb, nine-commit ancestry and clean
tracked/index state. Reviewed profiles/canonical schema-1 hashes, coded ROI/RGB
conversion, independent preprocessing, subprocess pipe cleanup, cooperative frame
budgets, raw/conflicting evidence, strict parsers, provenance, truth isolation and
optional/framework dependency boundaries. No new merge-blocking implementation
defect was found. Added a deterministic correlated PSM-8/13 wrong-hour regression;
matching 22 for rendered/expected 12 remains unverified evidence. This complements
the native dark-overlay regression and is not an accuracy claim.

Merge gate: `.venv/bin/python -m pytest` — 291 passed (30.27s); `npm test`
— 36 passed; `npm run typecheck` and `npm run build` in frontend — passed.
`.venv/bin/python backend/tests/smoke_local.py` initially failed because sandbox
socket creation was denied, then passed with narrowly scoped loopback authorization.
Browser, Windows and independent private evaluation remain outstanding.

All tracked merge candidates were reviewed as source, synthetic configuration/tests
and technical documentation; no generated media or private labels are tracked.
The original requirements.txt and four research scripts retain their recorded
SHA-256 hashes and untracked status. The authorized fast-forward follows this tested
closure commit; the receipt is recorded on the next feature branch.
