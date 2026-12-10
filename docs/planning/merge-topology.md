# Git integration topology and future workflow

## Preserved baseline

Original main: `b2d5e5837d0e107036f16a8c8fba07a535a1816c`; tracked tree: `38fb963c0d84f4fbe34851d8ecafdf8323b92859`;
reachable commits: **63**. Main/index were clean, only main existed, no
remote was configured, and one main worktree existed. The untouched local recovery
reference `backup/pre-merge-topology` preserves that exact original main and tree.
Do not push or delete this recovery reference during review.

## Verified boundaries and reconstructed integrations

Reflogs, commit ranges/parents, changed paths and delivery receipts established the
following real phase boundaries. Each range excludes its starting base. The final
audit was originally committed on main, not on an invented feature branch.

| Phase / original branch | Original base | First original commit | Original tip | Original commits | New merge | Parents (first, second) | Tree equals tip |
| --- | --- | --- | --- | ---: | --- | --- | --- |
| Project foundation / `chore/project-foundation` | `207835e` | `90f2fea` | `d27f11f` | 16 | `f757d3b` | `207835e`, `d27f11f` | Yes |
| Source inventory / `feat/source-inventory` | `d27f11f` | `014d3ac` | `06fb305` | 8 | `4cfd91d` | `f757d3b`, `06fb305` | Yes |
| Sequential video ingestion / `feat/video-ingestion` | `06fb305` | `7439450` | `0e314cb` | 7 | `e0c2701` | `4cfd91d`, `0e314cb` | Yes |
| Timestamp recognition / `feat/timestamp-recognition` | `0e314cb` | `3c0f1bd` | `f2294bb` | 10 | `7c66d2a` | `e0c2701`, `f2294bb` | Yes |
| Timestamp validation / `feat/timestamp-validation` | `f2294bb` | `dbb2e2f` | `c3c1765` | 10 | `6cfbc53` | `7c66d2a`, `c3c1765` | Yes |
| Construction events / daily Ist-Gantt / `feat/construction-events` | `c3c1765` | `4e7f567` | `fbc6991` | 10 | `c19f798` | `6cfbc53`, `fbc6991` | Yes |
| Final repository audit / `main` | `fbc6991` | `b2d5e58` | `b2d5e58` | 1 | `6bccb22` | `c19f798`, `b2d5e58` | Yes |

The initial repository baseline is `207835e`; it is the unchanged root, not a
fabricated merge. The foundation range starts after that baseline.

## Preservation proof before policy documentation

An isolated temporary worktree inside ignored workspace scratch hosted
`chore/reconstruct-merge-topology` from the verified baseline. Ordinary explicit
`git merge --no-ff` operations integrated the seven original tips in dependency order.
No rebase, cherry-pick, reset, forced update, amendment, backdating or conflict
resolution was used. Merge messages explicitly describe this current reconstruction.

After each merge, checks verified exactly two expected parents, tip ancestry, exact
tree-object equality with its original phase tip, zero tip-to-merge diff and clean
tracked/index/untracked status. The original main worktree stayed unchanged.

Final reconstructed commit before policy changes:
`6bccb221567f2ef8f8d3a70d3132786e8f67c589`.
Both the backup and reconstructed final tree were exactly:
`38fb963c0d84f4fbe34851d8ecafdf8323b92859`.
`git diff --exit-code backup/pre-merge-topology chore/reconstruct-merge-topology`
returned no differences. Every one of the original 63 commit hashes remains
reachable, preserving authors, messages and timestamps. Seven genuine merge commits
increase the reconstructed history to 70 commits.

Original main `b2d5e58` is an ancestor of the reconstructed head through the final
merge’s second parent. Only after these checks, `git merge --ff-only
chore/reconstruct-merge-topology` safely advanced main. This reference update did
not erase the reconstructed merge commits.

The one subsequent `docs: establish non-fast-forward feature integration workflow`
commit changes only AGENTS, README, the development workflow, ADR-004 and this
document. Application, tests, translations, profiles, dependencies, historical
delivery receipts and ignore rules remain unchanged. No private local configuration
was opened or copied. Original research files and exact local exclusions are retained.

## Honest graph interpretation

The original development commits already formed one linear sequence. They remain
a continuous lane alongside the new first-parent integration lane. Independent
isolated historical feature lanes would require changing original commit hashes;
that rewrite was deliberately avoided. Actual parent relationships, not a specific
viewer’s drawing, establish the integration boundaries. Historical fast-forward
receipts remain truthful and unmodified.

## Permanent convention

Start one coherent feature from verified main. Retain meaningful Conventional
Commits, review the final diff and execute relevant tests. With explicit task
authorization, integrate using `git merge --no-ff` and an English
`merge: integrate ...` message, then verify merged main before `git branch -d`.
Do not fast-forward or squash meaningful feature history by default. Local
`merge.ff=false` supports this preference; global/unrelated settings stay unchanged.

Safe explicitly authorized `--ff-only` reference updates to an already verified
integration graph are different from ordinary feature integration. Never force or
reset main to reorganize history. The [development workflow](development-workflow.md#feature-integration-convention)
contains the complete example; it does not authorize another software feature.

## Regression and final review

Topology/tree equality is not a substitute for software regression testing. After
this documentation commit, run from main:

```fish
.venv/bin/python -m pytest
.venv/bin/python backend/tests/smoke_local.py
```

From `frontend/`:

```fish
npm test
npm run typecheck
npm run build
```

The previous delivery recorded 443 Python and 50 frontend passes. New execution
results belong to the current final report; they are not presumed here. Browser
execution remains a separate prerequisite and no browser/dependency is downloaded.

Final checks must preserve the backup, verify all original commits remain reachable,
confirm only the authorized Markdown paths differ, audit current/reachable historical
content, and show clean main/index. Safely remove the fully merged temporary worktree/
reconstruction branch without force; preserve unique work. No temporary historical
feature refs are needed. No remote, push or release tag is created. Publication still
requires company ownership, licensing and destination approval. Push only reviewed
main after approval, never the recovery branch or all refs indiscriminately.
