# Independent video ingestion closure review

> Historical milestone receipt. Branch/status statements describe that delivery.
> Current integration and safe branch cleanup are recorded in [construction-event review](construction-events-review.md).

Starting state verified: branch `feat/video-ingestion` at `f01fb3b`, main `06fb305`,
six commits ahead and clean tracked/index state. Existing five untracked research
files remain byte-preserved and excluded from delivery.

## Findings and correction

Medium: default 300-second overall timeout included expensive synchronous consumers,
making later OCR work fail for reasons unrelated to decoder resource consumption.
Corrected DecodeLimits to retain a 300-second decoder-opening/frame-iteration budget
and an optional explicitly configured overall elapsed deadline (default None).
Progress now reports decoding_seconds, consumer_seconds and total elapsed separately.
Cleanup/hashing/progress-callback time is represented only in overall elapsed.
Regressions prove 1,200 seconds of simulated consumer work succeeds by default,
explicit overall deadlines still fail and a 400-second decoder exceeds its budget.
Byte limits, one-thread native decoding and cooperative cancellation remain intact.

No additional merge-blocking defect was found in same-frame pixel/timing association,
stream selection, one-based presentation ordinals, VFR/repeats, missing PTS, owned
RGB24 bytes, integrity, cleanup, consumer/cancellation partial results, exclusive
diagnostics or unknown-count EOF. ADR-008 remains Proposed for production decisions.
Native hard quotas, snapshot guarantees, clean-EOF truncation observability, Windows,
browser execution and complete camera-capture coverage remain open limitations.

## Executed merge-gate evidence

| Command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` | 202 passed in 24.80s; no skips |
| `npm test` in `frontend/` | 36 passed; 2.63s |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed, 48 modules; Vite 936ms |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed with scoped temporary loopback approval |
| `.venv/bin/python .build-tmp/final_audit.py` | Reviewed maintained source/docs, secret markers, output tracking, ignore probes; 99 unique IDs and 64 local links before this closure note |
| `git merge-base --is-ancestor main HEAD` | Passed |

Only synthetic inputs were processed. No registry/system installation, private
dataset access, telemetry, source upload or company information was used. Actual
merge receipt and next-branch base are recorded in timestamp-recognition delivery
after the authorized fast-forward, not presumed by this pre-merge note.
