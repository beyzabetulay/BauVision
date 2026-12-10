# Architecture decision records

Records dated individually (initial set 2026-12-04). **Accepted** means an explicit constraint selected in the
project brief; it does not mean the full feature is implemented or infrastructure
approved. **Proposed** means details need engineering/company review. Supersede
records explicitly; never rewrite history to hide a changed decision.

| ADR | Status | Decision |
| --- | --- | --- |
| [ADR-001](ADR-001-modular-monorepo.md) | Accepted | Modular monorepo |
| [ADR-002](ADR-002-company-controlled-deployment.md) | Proposed | Company-controlled deployment topology and operations |
| [ADR-003](ADR-003-dataset-storage-architecture.md) | Proposed | Immutable master dataset, manifests and application indexes |
| [ADR-004](ADR-004-git-branching-and-commits.md) | Accepted | Stable main, short-lived branches, reviewed Conventional Commits |
| [ADR-005](ADR-005-processing-application-separation.md) | Accepted | Framework-independent engine with application coordination |
| [ADR-006](ADR-006-configuration-driven-camera-profiles.md) | Accepted | Versioned camera profiles instead of embedded site settings |
| [ADR-007](ADR-007-timestamp-provenance-and-validation.md) | Accepted | Evidence-based timestamps and explicit ambiguity |
| [ADR-008](ADR-008-sequential-video-decoding.md) | Proposed | Optional PyAV sequential decoding with same-frame pixel/timing correspondence |
| [ADR-009](ADR-009-configurable-ocr-evidence.md) | Proposed | Configurable local OCR evidence and label-isolated evaluation |
| [ADR-010](ADR-010-conservative-timestamp-validation.md) | Proposed | Conservative timestamp validation and auditable review |
| [ADR-011](ADR-011-local-construction-event-slice.md) | Accepted for local architecture | Existing-archive construction events and daily observed timeline; detector reliability remains experimental |

Accepted choices are grounded in the brief, not external benchmarks. The exact
manifest schema, API contracts, production executor, native tool versions, hosting
and identity provider remain unconfirmed.
