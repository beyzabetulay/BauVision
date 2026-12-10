# Timestamp validation delivery review

> Historical milestone receipt. Branch/status statements describe that delivery.
> Current integration and safe branch cleanup are recorded in [construction-event review](construction-events-review.md).

## Recognition closure and Git receipt

Verified starting branch `feat/timestamp-recognition`, HEAD `6b4caa6`, main
`0e314cbfeb5ab02e4045d4466be5c035ae7fe54a`, nine feature commits and clean tracked/index
state. Reviewed schema-1 hash compatibility/schema-2 settings, coded ROI geometry/RGB,
all preprocessing strategies, local Tesseract pipes/thread cleanup and native limits,
timeouts/cancellation, raw evidence/conflicts, strict date/hour parsing, profile/frame
provenance, label isolation and dependency boundaries. No new merge-blocking defect
was found. Added deterministic PSM-8/13 wrong-hour regression in closure commit
`f2294bb test(ocr): close recognition review with correlated-error regression`.
Same-engine 22/22 agreement for expected 12 remains unverified.

Recognition merge gates: 291 Python tests (30.27s), 36 frontend tests, TypeScript,
frontend build and local HTTP smoke passed. The smoke initially failed with sandbox
socket PermissionError; narrowly scoped loopback authorization passed. Staging also
hit read-only `.git/index.lock`; specific authorized Git commands were used without
permission changes or replacement metadata. Checked clean tracked/index state,
ancestry, reviewed tracked candidates and unchanged hashes of all five untracked files.

Authorized commands completed successfully:

```bash
git switch main
git merge --ff-only feat/timestamp-recognition
git switch -c feat/timestamp-validation
```

Git reported **Fast-forward**, main `0e314cb` →
`f2294bb016b0a44149f1aa7baf705f92c0362b00`. Immediately afterward HEAD/main/recognition
were identical. New validation branch base and `git merge-base main HEAD` matched
that exact commit. No duplicate branch existed. Main remains at this recognition
closure commit; validation is unmerged. Retained all completed branch references;
no push, remote changes, rewrite, amendment or new feature after validation.

## Implementation and review findings

Created `timestamps/validation/{contracts,policy,slots,engine,temporal,review,streaming,
evaluation,__init__}.py` and synthetic-validation.toml. The engine is independent of
web/database/native image packages at import. It consumes existing immutable
recognition evidence and preserves source/fingerprint/profile/frame identities,
complete candidate/raw evidence references, policy/check/ambiguity and decision history.

Four states: VALIDATED under a defined provisional policy or human action,
REVIEW_REQUIRED for insufficient/conflicting evidence, UNRECOGNIZED without date/hour
candidates, REJECTED for identity/recipe failures or all complete combinations failing
constraints. Reasons distinguish range/weekday/cadence, missing/incomplete/conflicting
fields, profile/source/recipe mismatches, candidate caps, DST ambiguity/nonexistence,
unsupported zone mappings, repeats/possible gaps, ordering/unknown/evicted context,
partial runs and explicit human approval/correction/rejection.

Review-first is default. Explicit provisional consistency acceptance requires complete
unique date/hour/independent weekday, expected bounds, weekday/date match, cadence and
a single zone occurrence. A weekday cannot verify the hour; tests deliberately show
that valid-wrong 22 can still pass this experimental policy when the weekday matches.
No majority/confidence ranking or empirical correctness threshold is invented.

Temporal context is bounded to one prior usable observation per scoped source/stream
and a configured LRU source cap. Chronology requires caller assertion; PTS/order of
CSV rows does not establish it. Repeats and possible missing intervals are observations,
not capture recovery/deduplication. Unknown/conflicting/DST-ambiguous observations break
continuity. Checks can challenge acceptance but never fill/promote timestamps or
retroactively alter emitted decisions. Sources are isolated. UTC labels identify
slot boundaries only; no exact camera timestamp or missing minute/second is fabricated.
Pinned IANA data preserves Berlin autumn folds and rejects spring nonexistent hours.
Partial-hour zone mappings explicitly fail this version's UTC-hour contract.

Manual contracts append explicit actor/review ID/UTC audit time/reason/evidence and
human candidate corrections without replacing OCR. Fold resolution needs independent
human evidence. No persistent review queue or screen is added. A final source review
found registration profile digest was not initially carried through ExpectedSource;
`c9092cd` adds that binding and a regression so a newly selected OCR profile cannot
silently replace the registration's profile. Final slot-contract review also withholds
resolved storage keys when a mapping is unsupported, even if an occurrence survives
partial zone analysis (`fddca89`); a regression protects this boundary.

Streaming composes existing sequential ingestion and recognition, buffers one decision,
finalizes with outer integrity/run state and reports exact disposition/partial/failure
counters. Failed sinks retain an unconfirmed buffer and are not retried. Cancellation
is cooperative; emitted results remain provisional until the whole run succeeds.
Final cancellation-path review also found that a shared cancelled token could make
validation discard the partial evidence record returned by recognition. Commit
`42cbd27` preserves terminal partial recognition evidence before cancellation propagates;
a regression checks the last raw TSV/attempt survives. No application endpoint,
storage, job broker or executor is added.

Benchmark optional `--validation-policy` produces separate decision/policy outputs and
frame/event scoring after runtime returns. Labels never enter generation/validation;
changed-label tests leave calls and decision outcomes unchanged. Repeated frames use
manual event groups; any wrong accepted frame makes the group's acceptance wrong.
Civil date/hour scoring does not measure DST fold accuracy.

## Files and traceability

New tests: six files under `tests/unit/timestamps/validation` plus shared conftest
and `tests/integration/test_timestamp_validation.py`. Extended native recognition
integration through validation/cancellation and benchmark policy CLI. Updated
benchmark.py only for opt-in evaluation. No dependency or frontend implementation
changes were needed.

New architecture timestamp-validation.md, Proposed ADR-010 and this receipt; updated
README, CHANGELOG, AGENTS, camera/recognition/dataset/system architecture, ADR-007/009
and index, functional requirements, roadmap/workflow, recognition receipt and local
OCR guide. Added FR-VAL-001–008 without renumbering existing requirements. All future
application-facing flows still require DE/EN/TR and shared Light/Dark/System.

## Executed verification

| Exact command | Executed result |
| --- | --- |
| `.venv/bin/python -m pytest` | 371 passed in 32.29s, no skips/warnings |
| `npm test` in `frontend/` | 36 passed, six test files, 2.86s |
| `npm run typecheck` in `frontend/` | Passed |
| `npm run build` in `frontend/` | Passed, 48 modules |
| `.venv/bin/python backend/tests/smoke_local.py` | Passed with scoped temporary loopback authorization |
| `TMPDIR="$PWD/.build-tmp/validation-packaging" .venv/bin/python -m build --wheel --no-isolation --outdir .build-tmp/validation-packaging/dist` | Passed; directory created beforehand |
| `TMPDIR="$PWD/.build-tmp/validation-packaging" .venv/bin/python -m pip --isolated --disable-pip-version-check --no-cache-dir install --no-index --no-deps --upgrade --target .build-tmp/validation-packaging/installed .build-tmp/validation-packaging/dist/baufortschritt-0.1.0-py3-none-any.whl` | Passed offline, no dependencies downloaded |
| `.venv/bin/python -I -B .build-tmp/validation-packaging/verify_validation_wheel.py` | Passed: installed origin, metadata, policy/evidence, Berlin DST, streaming |

Earlier full gates passed 369 tests (34.02s) and 370 tests (32.16s). The slot-key
guard and cancellation-inside-recognition regression bring the final total to 371;
all passed and the final wheel was rebuilt/reverified. Frontend/typecheck/build/smoke
results above remain applicable: those implementations were unchanged by these
engine-only fixes. Targeted checks were run before implementation commits. Early synthetic test
assertions incorrectly expected a recipe change when PSM already equaled 7, and
rejection of the supported three-hour cadence; corrected those assertions and
reran successfully. These were test-authoring errors, not suppressed engine failures.

Native synthetic evidence: installed Tesseract on light/mid/gradient/dark overlays,
exclusive benchmark CLI with optional policy, and lossless WebM generated in workspace
test scratch through registration → sequential decoding → native recognition →
validation. Both frame ordinals and exact media PTS survive; repeated timestamps remain
two review dispositions. A cancellation run flushes partial evidence and reports
cancelled rather than success. Isolated subprocess imports block native/web/ORM stacks;
AST checks prohibit runtime imports of evaluation or benchmark.

Browser execution, Windows, independent company-data labeling/evaluation, other OCR
languages and production native isolation were not executed and remain outstanding.
Synthetic fixture success is not real OCR accuracy or a production security guarantee.
No browsers, dependency downloads, system packages, registries or external processing
were used; only the project's own built wheel was installed into ignored local scratch.

The Fedora/Fish command blocks were extracted and syntax-checked with
`fish --no-config --no-execute .build-tmp/validation-packaging/evaluation-guide.fish`;
this validates syntax only, not private-data execution. Repository-only audit
`.venv/bin/python .build-tmp/validation-packaging/audit_validation.py` passed:
156 maintained files, 112 unique requirement IDs, 94 local Markdown links, secret
markers, generated-output exclusions, five original hashes/untracked state and ignore
probes. Review of explicit candidate files is separate from pattern-based scanning.

## Local commits

- `dbb2e2f feat(validation): define versioned decisions and civil-hour slot contracts`
- `034fe91 feat(validation): check evidence and conservatively assess calendar and DST slots`
- `00217da feat(validation): check bounded explicitly ordered source sequences`
- `81fa203 feat(validation): preserve explicit human correction and review history`
- `28bbcd4 feat(validation): integrate cancellable streaming and preserve partial accounting`
- `44e59dc feat(validation): evaluate automatic policy separately from OCR recovery`
- `c9092cd fix(validation): retain registered source profile binding during review`
- `fddca89 fix(validation): withhold slot keys for unsupported timezone mappings`
- `42cbd27 fix(validation): retain partial evidence cancelled inside recognition`

The documentation delivery commit follows this receipt; final response records its
actual hash. Explicit paths only are staged after review and cached diff checks.

## Confidentiality and remaining boundary

Only the authorized repository and synthetic fixtures were used; no company media,
private profiles/labels/paths, IFC, schedules, credentials or other workspace inputs
were accessed or transmitted. Requirements.txt and the four original research scripts
remain untracked and byte-preserved with their starting SHA-256 values. Generated
media/reports/builds/installed-wheel scratch remain ignored, never committed. Local
Git permission requests were command-specific; no global settings/remotes changed.

Independent evaluation remains user-operated as documented in the Fedora/Fish guide.
No production accuracy threshold, persistent dataset, review database, actual image
retrieval, deduplication algorithm, daily/weekly sampling, frontend review,
authentication, deployment or quantitative construction analysis is implemented.
Next suggested branch: `feat/dataset-storage`, after separate authorization and
review of storage/publication contracts. It has not been created or started.
