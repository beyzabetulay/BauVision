# Construction-information roadmap

Milestones are ordered research/product gates, not delivery-date promises or
permission to start another feature. The primary objective is useful camera-based
construction information, a Bauereignisprotokoll and a daily observed schedule, then
future evidence-linked Primavera Soll–Ist comparison. OCR is supporting infrastructure.

## Completed supporting work

Foundation, source inventory, sequential video ingestion, configurable timestamp
recognition and conservative timestamp validation are integrated into main.
FR-INV/VID/OCR/VAL IDs retain their meaning and evidence; independent company OCR
accuracy, native hard isolation, browser and Windows gates are not thereby completed.
The construction-event slice (FR-EVT-001–009) adds existing images, the configured
crane detector, temporal candidates, daily summaries, local results and the diary/
daily timeline. Its synthetic verification is recorded in the
[delivery review](construction-events-review.md); general reliability remains open.

## Primary research and product sequence

| Step | Scope | Evidence needed before claiming dependable use |
| --- | --- | --- |
| 1 | Camera data preparation: reuse existing archives and reviewed available dates | Provenance, safe references, explicit unknown precision; no re-extraction requirement |
| 2 | Visual observability research | Independent human descriptions of what one camera can actually show |
| 3 | Classical image-processing experiments | Separate construction changes from weather/lighting/sky/vegetation/player overlays |
| 4 | Construction observations | Evaluate configured crane mast method across diverse held-out conditions; FR-EVT-001/002/003 |
| 5 | Temporal event candidates | Group repeated captures, persistence, uncertain boundaries and gaps; FR-EVT-004 |
| 6 | Construction diary | Useful evidence-linked daily/operator review workflow; FR-EVT-005/006/007/008/009 |
| 7 | Daily observed timeline | Dates, intervals, manual milestones/spans and unavailable Soll, without activity-completion claims; partial FR-INT-003 |
| 8 | Additional detectors | Excavation/ground state, foundation/slabs, stock, walls/columns, storeys; one evidence-backed method at a time |
| 9 | Optional small local pretrained models | Only if classical methods are insufficient, with licensing/company/resource approval; no training/fine-tuning |
| 10 | IFC-assisted analysis where appropriate | Coordinate/unit/visibility evidence; FR-INT-001 |
| 11 | Primavera P6 integration | Approved exchange format, calendar/revision/activity mapping; FR-INT-002 |
| 12 | Evidence-linked Soll–Ist | Planned versus observed and unknown, without automatic completion equivalence; FR-INT-003/004 |

## Deferred supporting infrastructure

The comprehensive immutable master-dataset design (FR-DAT-001–009, ADR-003) is
**Proposed and deferred as a prerequisite**, not deleted or renumbered. A complete
storage redesign, deduplication, sampling subsystem or timestamp optimization campaign
is not necessary to use the current existing archive slice. Evolve only the concrete
storage/index needs demonstrated by research; do not automatically start
`feat/dataset-storage` or another detector branch.

Bildvergleich remains a controlled selection scaffold; actual comparison retrieval,
registration, illumination normalization and quantitative change interpretation
(FR-APP-002/003/004, FR-ANA-001–006, FE-CMP) are future independent work. The new event
image-evidence endpoint does not claim completion of those requirements.

Authentication, project authorization, company infrastructure, native isolation,
retention, backup/restore, performance envelope and independent accessibility/Windows
validation remain release gates under NFR-AUTH/ISO/DEP/FILE/BCK/PER/UX/WIN. Local
operator access is explicitly loopback-only, not a shortcut to real multi-user service.

## Next research recommendation

Prepare independently described examples of excavation/visible ground changes,
foundation/slab appearance, material-stock changes, wall/column visibility and storey
silhouette transitions. First establish observability, ROI and visibility rules;
compare simple color/texture/edge/geometry features, then temporal persistence.
Keep development and untouched evaluation groups separate. No detector implementation
or model acquisition starts without another explicit task.
