# Video ingestion delivery review

> Historical milestone receipt. Branch/status statements describe that delivery.
> Current integration and safe branch cleanup are recorded in [construction-event review](construction-events-review.md).

## Inventory review, merge and branch receipt

Actual starting branch/tip matched `feat/source-inventory` / `c4b5f57`, seven commits
ahead of main `d27f11f`. Independent source review found no Critical/High or
merge-blocking defect in its metadata-only scope. Existing identity, isolation,
mutation, precise metadata, stream policy, local execution, sanitized error and retry
tests were rerun, not accepted from historical reports. See the
[closure record](source-inventory-closure.md) for all pre-merge gates.

Committed `06fb305 docs: record independent source inventory closure review`.
Reconfirmed clean tracked/index state, main ancestry and preserved untracked files,
then executed the explicitly authorized local merge:

```bash
git switch main
git merge --ff-only feat/source-inventory
git switch -c feat/video-ingestion
```

Git reported **Fast-forward**, main `d27f11f` →
`06fb3055d40677541708f74086e1a58961f687dd`. HEAD/main/source-inventory resolved to
that exact commit before implementation. Completed branches remain available.
Video ingestion stays unmerged; no remote, push, rewrite or release tag operation.

## Implemented files and scope

New engine modules under `src/baufortschritt/ingestion/`:
`frames.py`, `progress.py`, `decoder.py`, `streams.py`, `video.py`, `diagnostic.py`.
Updated engine exports/error codes, shared ffprobe selection and cancellable bounded
fingerprinting. No application/ORM/OCR/CV dependency or new API/frontend feature.

Created `tests/unit/ingestion/test_video.py` and
`tests/integration/test_video_ingestion.py`; extended `test_ffprobe.py` for normalized
string stream indices. Updated `pyproject.toml` and `requirements-dev.lock` for the
optional `av==16.0.1` video extra. Base imports remain independent of PyAV.

Created the [video specification](../architecture/video-ingestion.md), proposed
[ADR-008](../decisions/ADR-008-sequential-video-decoding.md) and this review. Updated
README, CHANGELOG, AGENTS, system/inventory architecture, ADR index, functional and
non-functional requirements, roadmap/workflow and the historical inventory-review
header. FR-VID-001–005 add stable IDs without renumbering existing requirements.

Frames have owned RGB24 bytes, same-frame integer PTS/Fraction time base, coded
dimensions and display hints, plus independent source/content/project/camera/stream
provenance and one-based decoder-output ordinals. No capture timestamp is inferred.
Every emitted frame is retained for consumption; no nominal-FPS resampling, skipped
repeats or synthesized gaps. One preflight and one successful-completion hash plus
per-frame observations enforce the documented observable-integrity contract.

## Dependency decision and provisioning

PyAV was absent. The user explicitly approved a scoped binary-wheel download and
local `.venv` installation. Reviewed wheel:
`av-16.0.1-cp312-cp312-manylinux_2_28_x86_64.whl`, SHA-256
`daecc2072b82b6a942acbdaa9a2e00c05234c61fef976b22713983c020b07992`.
It declares Python >=3.10 and no additional Python dependencies. No NumPy/system
package/browser was installed. Native libraries are bundled in the downloaded PyAV
wheel inside `.venv`; the engine's own wheel remains pure Python.

The initial sandbox PyPI request failed DNS resolution; the narrowly approved
repeat downloaded the wheel into `.build-tmp/decoder-wheels` using `.pip-cache`,
then `pip install --no-index --no-deps` installed it locally. No company payload or
source data was transmitted. Future registry access still requires approval.

PyAV's direct AVFrame pixel/timing association avoids independently zipping a raw
image stream with ffprobe/showinfo. OpenCV position properties were not assumed
exact. The recorded runtime is PyAV 16.0.1, with libavcodec 62.11.100, libavformat 62.3.100,
libavutil 60.8.100, libavfilter 11.4.100, libswscale 9.1.100 and libswresample 6.1.100.
CLI FFmpeg/ffprobe 9.0.2 is a separate installed toolchain. Production provisioning,
platform support, licensing review and native resource isolation remain unconfirmed.

## Executed final verification

| Exact command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` | 200 passed in 23.38s, no skips/warnings |
| `npm test` in `frontend/` | 36 passed, six files, 3.00s |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed, 48 modules, Vite 959ms |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed with scoped temporary loopback approval; health/HTML/proxied catalog |
| `TMPDIR=/home/beyza/Projects/Baufortschritt/.build-tmp .venv/bin/python -m build --wheel --no-isolation` | Passed |
| `TMPDIR=/home/beyza/Projects/Baufortschritt/.build-tmp .venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --upgrade --target .build-tmp/video-wheel dist/baufortschritt-0.1.0-py3-none-any.whl` | Passed; offline local-wheel installation |
| `.venv/bin/python -I -B .build-tmp/verify_video_wheel.py` | Passed; installed-wheel import origin, optional dependency declaration and five native decoded frames. Script is ignored verification scratch. |

The 45 added Python cases include nine video integration cases. Native fixtures use
six distinguishable RGB frames, including a deliberate repeat, in MP4/H.264 and
WebM/VP9 at 34×18 (testing RGB stride removal). CFR and VFR counts/pixels match.
VFR media times are exactly `[0, 40, 160, 240, 440, 600] / 1000` seconds; independent
ffprobe frame facts agree with the corresponding decoded images. H.264 packet
PTS/DTS differences prove delayed/reordered frame handling is exercised.

Other cases verify a selected default second video stream, coded orientation with
90-degree display matrix, registered truncated/invalid input failure, byte limits,
native cancellation/consumer failures, PNG CRC/decompressed pixels and provenance,
exclusive diagnostic paths, and an isolated engine import with PyAV/CV/web/ORM/OCR
packages blocked. Unit cases exercise exact/unknown/negative/regressing timing,
mutation/replacement/missing/denied files, source/stream/count mismatch, exceptions,
cleanup, cancellation during hashing, progress and 10,000 streamed frame records
under a 3 MiB Python tracemalloc ceiling. That ceiling is not native RSS evidence.

Initial new-test failures were corrected: a test incorrectly compared separately
sampled elapsed times for exact equality; the rotation fixture's old FFmpeg metadata
flag did not write a display matrix. The corrected `-display_rotation` fixture passed.
A raw filter string removed its Python escape warning. No failed required check
remains. Browser execution, Windows, manual accessibility and native hard resource
quotas were not verified and are not reported as passing.
Final staged review also fixed diagnostic manifest-handle cleanup when its initial
write/flush fails; the new simulated disk-failure regression passes. No unresolved
Critical/High or merge-blocking source-inventory defect was found. Native sandbox,
Windows and complete-coverage certification remain future requirements.

## Security, limits and next boundary

Only authorized workspace files and synthetic fixtures were accessed. Real media,
private workspaces, company schedules/IFC and confidential project information were
not used. Native media access is local/read-only with opaque names, demuxer/protocol
allowlists and denied nested I/O. No processing/storage service, telemetry, arbitrary
filesystem endpoint or frontend redesign was introduced. Generated media, diagnostics,
builds, caches and wheels remain ignored. Stage explicit reviewed paths only.

Five original untracked files remain byte-preserved: `requirements.txt` and
`experiments/02_image_quality/{create_validation_sheet,ocr_benchmark,ocr_hour_benchmark,ocr_split_benchmark}.py`.
No research script is staged merely because a secret-pattern scan passed.

Repository-local audit `.venv/bin/python .build-tmp/final_audit.py` passed for
113 maintained files, 99 unique requirement definitions and 64 local Markdown links,
secret markers, ignore probes and generated-output tracking. Hashes of all five
preserved files match their starting values. The audit helper is ignored verification
scratch; every staged diff is reviewed separately before each local commit.

Cancellation is cooperative between native calls/frames/consumers/hash chunks; it
cannot interrupt a stuck C call or callback. Source checks are not a hostile-writer
filesystem snapshot. Python streaming and configurable limits are not hard native
RAM quotas. Unknown-count EOF explicitly warns about unverified coverage; clean-EOF
truncation may be unobservable. Consumers own provisional side effects and retries;
diagnostic failures may leave incomplete diagnostic files, never a published dataset.
Native hostile-media safety, production performance, authentication and deployment
remain separate release gates. Foundation/inventory closure is not production readiness.

Recommend `feat/timestamp-recognition` only after review and separate authorization.
Scope: configured ROI consumers, independent date/hour candidates, raw OCR evidence,
method/tool/profile provenance and unknown/review states. Keep recognition separate
from validation/promotion; do not infer capture dates from media PTS. No permanent
dataset or production accuracy claim. The next branch has not been started.
