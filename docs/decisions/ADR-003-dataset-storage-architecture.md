# ADR-003: Dataset and storage architecture

Status: Proposed (schema/storage review pending). Date: 2026-12-04.

## Context

Datasets must preserve originals, frame provenance, exact precision and ambiguity,
support camera isolation, reproduce selections and avoid duplicate subset images.
Filenames alone cannot represent collisions, DST or undecided evidence.

## Decision proposal

Use company-controlled immutable source/master-image storage, timestamp-slot image
filenames and versioned manifests. Separate project/camera namespaces. Publish
immutable dataset revisions after integrity/accounting checks; daily/weekly subsets
reference master image IDs. PostgreSQL will index application entities, permissions,
job state and review history through backend adapters. The engine does not use ORM
models. Treat manifests as portable dataset records and indexes as rebuildable.

## Consequences and open approval

Stable image identity is independent of filename. Collision/DST suffixes and explicit
review decisions preserve competing evidence. Publication needs filesystem/database
reconciliation and concurrency/failure tests. The exact manifest schema, supported
archive formats, storage filesystem, retention, quotas and indexing rules remain
proposed in [dataset-storage](../architecture/dataset-storage.md).

Alternatives: image blobs inside the relational database (backup/serving tradeoffs),
filenames-only archives (lose evidence), daily/weekly physical copies (waste storage),
mandatory cloud object storage (outside policy).
Traceability: FR-DAT-001–009, FR-ING-006–010, NFR-REP-001, NFR-FILE-002.
