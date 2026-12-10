# Non-functional requirements

All criteria are proposed verification/release gates unless explicitly described
as implemented. Security controls must exist before real deployment. This document
does not certify security, accessibility, performance or regulatory compliance.

Local Compose provides partial NFR-DEP-001/SEC-001/REP-001/EXT-002/OPS-001 evidence:
digest-pinned CPU images, reviewed runtime pins, real local HTTP/evidence checks,
internal backend, loopback-only frontend, explicit build contexts, health/resource/log
limits and persistent review/cache reuse. `backend/tests/test_container.py`,
`backend/tests/smoke_docker.py` and `backend/tests/audit_docker_contexts.py` cover these
boundaries. Debian security packages are resolved at build time; a container is not
an approved company host, immutable package mirror, backup policy or authentication.
See the [Docker guide](../user-guide/docker.md).

| ID | Requirement | Measurable acceptance criteria |
| --- | --- | --- |
| NFR-SEC-001 | Confidentiality | Development/tests use only synthetic fixtures. A reviewed candidate-file inventory and staged diff contain zero secrets, company inputs or generated analysis outputs. Logs and errors omit OCR payloads, private paths and sensitive identifiers by default. |
| NFR-DEP-001 | Company-controlled deployment | All runtime services/data volumes run on approved company infrastructure. No external storage, telemetry or processing endpoint is needed; verify the full acceptance suite with outbound access disabled. Actual host approval remains open. |
| NFR-MNT-001 | Maintainability | Engine imports no API/ORM/application modules. Each implemented capability has an owner module, documented public contract and requirement-linked tests; architecture changes update an ADR. |
| NFR-TST-001 | Testability | Offline pytest succeeds from the repository root using synthetic fixtures. Adapter-dependent tests declare prerequisites and never silently replace failed execution with mocks reported as real OCR/media tests. Frontend milestones add Vitest and Playwright acceptance checks. |
| NFR-REP-001 | Reproducibility | Record source/profile hashes, review revision and actual Python, FFmpeg, Tesseract, OCR language-data and library versions per run. Identical environment reruns satisfy FR-DAT-007; a future approved lock and pinned deployment image are required before production. |
| NFR-AUD-001 | Auditability | Imports, processing decisions, manual timestamp changes, publication and exports carry actor/job/revision/time/reason. Original values remain reconstructible after correction. Access and retention for audit records are company-controlled. |
| NFR-ERR-001 | Error handling | Malformed configuration/media, permission errors, disk-full, decoder failures and interruption produce classified failures with recovery guidance. Tests confirm zero original-file mutations and no published partial revisions for each failure case. |
| NFR-PER-001 | Resource bounds | Before pipeline acceptance, approve a reference hardware/input-size envelope, memory limit, CPU/concurrency limit, disk budget and timeout. Stream frames without retaining the whole video; instrument peak memory, throughput and temporary disk usage on synthetic long inputs. Exceeding a configured quota fails safely. No throughput guarantee exists yet. |
| NFR-PER-002 | Responsive operations | Before application acceptance, approve job heartbeat/polling targets and cancellation latency under the reference load. Tests measure progress events and cancellation at stage boundaries; requests must return a job ID without waiting for media processing. |
| NFR-WIN-001 | Windows-compatible usage | Pure engine tests pass on approved Windows and Linux Python environments. Use pathlib, argument-array subprocess calls and platform-independent filenames. Test drive paths, spaces, Unicode and DST on both systems before claiming portability. Windows is planned, not tested here. |
| NFR-UX-001 | Accessibility/usability | Target WCAG 2.2 AA pending company validation. Core selection/import/review/comparison flows work by keyboard with visible focus, labels, screen-reader status and non-color state indicators. Validate with automated checks plus documented manual keyboard/screen-reader review. |
| NFR-ISO-001 | Multi-project isolation | With two synthetic projects, cross-project listings, direct object IDs, jobs, files, reports, exports and caches reveal zero unauthorized records. All lookups are scoped by authenticated project membership; IDs alone grant no access. |
| NFR-AUTH-001 | Authentication | Before real multi-user deployment, every API/media/job/export route rejects unauthenticated access; sessions expire/revoke and logout works. Identity provider, session strategy and service-account policy require IT approval. No anonymous production mode. |
| NFR-AUTH-002 | Project-level authorization | Proposed viewer/reviewer/manager/admin capabilities must be approved and deny by default. Tests cover each operation and role, including direct object access, camera access, manual review, import, cancellation and exports across projects. |
| NFR-FILE-001 | Safe file handling | Reject traversal, absolute names and symlink escapes in untrusted upload/archive/storage names; reject unsupported media and executable upload content. Engine runtime may receive an explicitly caller-authorized local reference, including an absolute path, contained within its authorized root; no arbitrary-path endpoint. Test both authorized references and escaping paths. Archive extraction enforces member count, expanded-byte and compression-ratio limits. Never build shell commands from user input; enforce upload/decoder runtime and file-size limits. |
| NFR-FILE-002 | Safe publication | Atomic publication and exclusive revision creation tolerate concurrent writers and interrupted writes. Fault-injection tests prove existing revisions and source hashes remain intact. Validate resolved storage destinations remain within the authorized project root. |
| NFR-BCK-001 | Backup/recovery | IT approves retention, RPO/RTO, encryption and owners. Before production, restore metadata, originals, review history and immutable datasets into an isolated company environment; verify hashes and record achieved recovery time/data-loss interval against approved targets. |
| NFR-EXT-001 | Extensibility | An engine import/profile-loading smoke test succeeds while optional API/ORM/CV packages are blocked. Future alternate source adapters implement the same accounting/provenance contract without changing timestamp/domain logic. |
| NFR-EXT-002 | No mandatory external services | Core processing works without cloud accounts, external APIs, public CDNs, remote fonts or license-validation calls. All browser resources and OCR language data are company-hosted. Package acquisition is a separately approved provisioning step. |
| NFR-I18N-001 | Internationalization | German is default; German, English and Turkish are mandatory for all current/future UI, accessibility labels and status/error states. Tests enforce nonempty translation-key parity, persisted preferences, document language and locale-aware date/time/number formatting without resetting scope/date/hour selections. Civil dates must not shift through browser timezone conversion; actual capture instants use the explicit camera zone. No external translation service. |
| NFR-UX-002 | Reusable appearance preferences | Light/Dark/System use shared semantic tokens across all pages, preserve the orange accent and default new users to Light. Test persistence, live system changes, header/Settings synchronization, storage failure, keyboard controls and selection preservation. Test critical text pairs ≥4.5:1 and focus against surface ≥3:1 in both palettes, including input/selected/status roles; do not infer full accessibility certification from token tests. |
| NFR-OPS-001 | Observability | Job status exposes stage, counters, classified errors and sanitized diagnostics. Logs are local/company-controlled with rotation and disk quotas; disabling outbound traffic loses no required observability. |
| NFR-DATA-001 | Retention and deletion | IT/data owners approve retention and project deletion policies. Deletion previews referenced sources/revisions/subsets; audited deletion never corrupts another project or leaves unauthorized public exports. Backups and legal retention follow approved policy. |

Authentication, authorization, backup, performance, Windows and accessibility gates
are unimplemented. Foundation evidence covers configuration/dependency boundaries,
synthetic API contracts, frontend component/build checks and local HTTP wiring;
it does not certify operational gates. See the [completion review](../planning/foundation-completion-review.md).
The [UI refinement review](../planning/ui-refinement-review.md) separately records
user-supplied manual baseline feedback, updated preference/comparison tests and
browser verification limits.

Source inventory adds partial evidence for NFR-SEC/FILE/REP/EXT/TST: path-free records,
sanitized errors, bounded hashing, authorized roots, precise metadata, profile/tool
provenance and synthetic native/dependency tests. It is not a native sandbox or
filesystem snapshot; response limits apply after capture and hostile mutation races,
OS process quotas, persistence and authorization remain future release requirements.
See the [source inventory specification](../architecture/source-inventory.md).

Sequential decoding adds partial NFR-PER/FILE/ERR/AUD/TST/EXT evidence through exact
frame provenance, owned streaming buffers, pre/post integrity checks, cooperative
limits/cancellation, native version records and synthetic MP4/WebM/VFR tests.
The [video specification](../architecture/video-ingestion.md) distinguishes normal
EOF from verified coverage and documents in-process native allocation/blocking limits.
No CPU/RAM throughput envelope, hostile-media sandbox, Windows or production gate is
certified. The optional PyAV dependency is lazy; base engine imports remain usable
without the video/application/CV stacks.

OCR evidence adds partial NFR-TST/ERR/AUD/PER/FILE/REP/EXT evidence through exact
profile/frame/recipe/tool provenance, crop/attempt/output caps, process timeout and
cancellation cleanup, injected boundaries and real synthetic Tesseract tests. Existing
native dependencies are optional/lazy and base imports remain image-stack independent.
Evaluation is local and label-isolated; reports can contain sensitive raw OCR and
must remain company-controlled. Native image allocations/worker isolation, multilingual
Tesseract provisioning and independent real-world reliability are not certified.


The local construction-event slice provides bounded sequential images/metadata,
content/configuration-aware caching, exclusive JSON publication, scoped ID-based
image reads and optimistic append-only reviews (FR-EVT-006/007/008). These are partial
NFR-PER/FILE/AUD/ERR/I18N/EXT evidence, not hard native isolation, authenticated
multi-user authorization, crash/power-loss recovery or a measured 16 GB capacity
certification. See [construction-event architecture](../architecture/construction-events.md).
