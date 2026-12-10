# ADR-011: Existing-archive construction events and daily observed timeline

Status: Accepted for the requested local architecture and scope (2026-12-10).
Camera-specific detector parameters and empirical reliability remain experimental,
not approved universal policies or production deployment decisions.

## Context

The objective is useful construction information and an evidence-linked camera-based
Ist-Terminplan, eventually compared with Primavera Soll. Existing lossless images and
reviewed partial dates are already useful; another OCR campaign or comprehensive
master-dataset implementation would delay the first useful event workflow.

## Decision

Reuse the framework-independent engine/FastAPI/React architecture. Add one real
classical CPU detector for configured red mast visibility, a small detector protocol,
explicit observation/candidate/manual contracts, temporal appearance intervals and
calendar-day summaries. Preserve reliable optional hours/exact supplied timestamps;
do not infer camera dates from media timing. Weekday OCR is not required.

Use a bounded local JSON result/cache store with exclusive complete-file publication,
separate authorized image-root bindings and append-only optimistic review revisions.
Do not introduce a broker/database/GPU/model stack. The API reads precomputed results;
Bautagebuch and daily Ist-Gantt share evidence and scope. Duration bars require
explicit manual activity bounds; visibility intervals and milestones have different
semantics. No automatic completion, removal or progress percentage is generated.

Private operation is explicit operator-configured and loopback-only. Existing
synthetic defaults, DE/EN/TR, Light/Dark/System and comparison intent remain.
Authentication is still required before real multi-user deployment. Review identity
references are not authenticated identities. All development fixtures remain synthetic.

## Consequences and amendments

ADR-003's comprehensive master dataset remains Proposed, but is no longer the next
mandatory prerequisite. ADR-007/009/010 remain supporting timestamp infrastructure;
their hour-only OCR policy does not prohibit day-only or reliable exact manually
supplied construction-observation times. No timestamp engine is redesigned.

The detector can fail under weather/occlusion or red distractors; persistence and
review do not establish independent accuracy. JSON bounds, Linux-tested publication,
cooperative native-call cancellation and single-operator recovery limits are explicit.
Future detectors require separate research/evaluation. Company-data evaluation,
browser execution, Windows, backups and production security remain open gates.

Alternatives rejected for this slice: repeat full video extraction; require complete
OCR; preload/copy all images; cloud AI/model downloads; add PostgreSQL/Redis/Celery;
turn first visibility into an installation/completion claim.

Traceability: FR-EVT-001–009, FR-INT-003/004, NFR-MNT/FILE/I18N/SEC/EXT.
