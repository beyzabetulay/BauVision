# Development roadmap

Milestones are ordered acceptance gates, not delivery-date promises. Do not start a
later milestone automatically. Every implementation branch cites requirements and
uses synthetic fixtures before separately approved company validation.

| Milestone | Scope and requirement traceability | Exit gate |
| --- | --- | --- |
| F: project foundation | Validated package/config, requirements, architecture, tests, research separation and local application shell; partial FR-PRJ-003/004, FE-SCF-001–006, NFR-MNT/TST/EXT | Offline checks pass, limitations documented and reviewed logical local commits on foundation branch. See the completion review for executed evidence. |
| D1: source inventory and contracts | FR-ING-001/002/003/008, FR-PRJ-002/004; manifest/accounting draft | Approve source/manifest schema and adapter contracts. Synthetic MP4/WebM/image sources preserve hashes and account for every decoded frame/member; errors report incomplete coverage. No OCR accuracy claims. |
| D2: timestamp evidence and review records | FR-ING-004/005/009/010, FR-DAT-003 | Date/hour candidate separation, semantic profile checks, DST/error fixtures, null unknowns and evidence-based review decisions; independent pilot validation plan approved before OCR promotion. |
| D3: reusable master dataset | FR-ING-006/007/011, FR-PRJ-005, FR-DAT-001–009 | Immutable publication, duplicate/collision handling, explicit gaps, manifests, daily/weekly references, repeat-run equivalence, cancellation/disk-full/concurrency integrity tests. This completes the first product milestone. |
| A: secure employee application | FR-PRJ-001/002, FR-APP-001/005/006, FE-NAV, FE-THM, NFR-AUTH/ISO/I18N | FastAPI/React/PostgreSQL foundation, mandatory German/English/Turkish resources and reusable Light/Dark/System preferences, authorized project/camera/import/archive/review/report flows. Authentication and project policy tested before real multi-user access. |
| C: Bildvergleich | FR-APP-002/003/004, FE-CMP-001–007 | Independent calendars/hours, actual stored images, noon-missing alternatives, verified availability, synchronized zoom/slider and accessibility checks using Vitest/Playwright. |
| V: validated visual analysis | FR-ANA-001–006, FE-CMP-008 | Quality, registration, illumination, ROI and persistent change evaluated on independent labeled data with approved numerical metrics; limitations visible in reports. |
| I: BIM and schedule evidence | FR-INT-001–004 | Synthetic IFC and approved P6-export contracts, coordinate/calendar semantics, traceable Soll–Ist Gantt, explicit unknowns and validated interpretation. |
| O: operational release gate | NFR-DEP/AUTH/BCK/PER/FILE/UX/WIN | IT-approved infrastructure/identity, measured capacity and recovery targets, successful restore/security/Windows/accessibility acceptance. No real deployment before these gates. |

## Recommended next branch

After human review of the completed foundation branch:
`feat/source-inventory`. Begin D1 with source inventory/provenance contracts and
synthetic fixtures; do not jump directly into production OCR. Before media adapters,
confirm local FFmpeg availability and approved tool versions within the permitted
environment. Missing tools are a reported prerequisite, not authorization to install.

## Decisions requiring owners

| Decision | Owner to confirm | Needed before |
| --- | --- | --- |
| Manifest schema, frame grouping, supported archive formats and evidence policy | Engineering/product | D1/D2 |
| Camera operating windows, cadence, timezone rules and review responsibility | Product/project operations | D2/D3 |
| Independent OCR validation set, labeling protocol and acceptance thresholds | Engineering/domain reviewers | D2 automatic promotion |
| Storage platform, path rules, quotas, native-tool versions and reproducible provisioning | Engineering/IT | D3/production |
| User roles, project permissions, identity provider and session policy | IT/security/product | A and real multi-user use |
| Hosting, network controls, backups, RPO/RTO, retention and operational ownership | IT/data owners | O |
| Performance envelope and job responsiveness targets | Engineering/operations | D3/A |
| Accessible UI validation, Turkish translations and German help review | Product/employees | C/O |
| CV validation metrics, calibration and evidence for quantitative claims | Engineering/domain specialists | V/I |
| Approved Primavera P6 exchange format and IFC coordinate conventions | Planning/BIM teams | I |

No reliable metric excavation volume or whole-project completion is inferred from
a single uncalibrated camera. Schedule completion needs linked, validated evidence.
Unknowns remain visible rather than being converted to progress percentages.
