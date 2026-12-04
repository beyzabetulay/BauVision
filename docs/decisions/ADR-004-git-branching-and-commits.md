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
