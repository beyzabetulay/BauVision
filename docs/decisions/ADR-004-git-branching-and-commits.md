# ADR-004: Git branching and commit strategy

Status: Accepted (explicit project workflow). Date: 2026-12-04.

## Context

Research and company data must remain protected while maintainable production
code evolves. Existing commits/work must survive and human review is required.

## Decision

Use stable tested `main`, `chore/project-foundation` for the foundation and short-lived
feature/fix branches thereafter. Preserve an existing initial exclusion commit.
Inspect an existing foundation branch instead of duplicating it. Use small
Conventional Commits with English messages; stage explicit reviewed files, inspect
staged diffs and run relevant tests before committing. Never use `git add .`, amend,
rewrite history, force push or merge foundation into main automatically.

## Consequences

Reviewers receive bounded changes with requirement IDs and real validation evidence.
Secrets/data/generated outputs are not committed. Repository ignore rules complement
manual file review. Read-only Git metadata blocks branches/staging/commits; do not
bypass permissions or invent commit hashes. See the [workflow](../planning/development-workflow.md)
and [execution record](../planning/foundation-review.md).

Alternatives: direct ongoing feature work on main, long-lived environment branches,
automatic merges (do not meet the requested review workflow).
Traceability: NFR-SEC-001, NFR-MNT-001, NFR-TST-001.


## Authorized consolidation amendment (2026-12-10)

The current task explicitly authorizes reviewed local integration, followed by
safe deletion of fully merged inactive local branches when no worktree depends on
them. Commit history and unique work must remain. Use `git branch -d`, never force
deletion or history rewriting. Final main must pass regression/smoke and be clean.
The user alone reviews and pushes to an approved destination; no remote is changed.

## Non-fast-forward feature convention amendment

Status: Accepted by explicit user instruction. Future completed features start from
verified main, retain meaningful Conventional Commits, pass review/relevant tests,
and integrate with `git merge --no-ff` and a meaningful `merge: integrate ...` message.
Verify merged main before safely deleting the fully merged inactive feature ref.
Do not fast-forward or squash meaningful feature history by default. The repository
uses local `merge.ff=false`; global/unrelated settings and remotes stay unchanged.

A verified fast-forward reference update to an already reconstructed integration
graph is a separate authorized operation, not a feature-integration default.
The initial hash-preserving reconstruction was subsequently superseded by the
explicitly authorized unpublished-history rewrite documented in the
[reconstruction record](../planning/merge-topology.md). Historical fast-forward
deliveries are still recorded honestly; reconstructed merges are created now.

## Independent feature ancestry amendment

Each new feature starts from the latest verified main merge commit, never an old
feature tip. Retain individual Conventional Commits; merge with `--no-ff`. Verify
two merge parents, the first feature commit's parent, and a merge base equal to the
first merge parent. Do not rewrite history during ordinary development. The one-time
local rewrite was explicitly authorized, preserves original author metadata/messages
and exact phase trees, and retains recovery references locally. It is not a general
authorization to reorganize future history or publish backup references.
