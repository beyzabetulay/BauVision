# Frontend requirements and employee workflows

The frontend is a core product deliverable. A local shell now implements navigation,
synthetic selections, honest placeholders, German/English/Turkish switching,
Light/Dark/System preferences and independent comparison date/hour controls. Business
workflows below remain future requirements unless marked as scaffold scope. Target: React, TypeScript,
Vite, Vitest and Playwright. Scope: FR-APP-001–006, FR-INT-003, NFR-UX-001,
NFR-I18N-001 and NFR-AUTH-001/002.

## Foundation scaffold acceptance

These IDs supplement the unchanged future business requirements below; a passing
scaffold test does not implement image comparison, imports or real project management.

| ID | Acceptance criteria |
| --- | --- |
| FE-SCF-001 | All eleven requested pages have working keyboard-accessible navigation, headings and unknown-route recovery. Unimplemented pages explicitly state planned/unavailable. |
| FE-SCF-002 | Dashboard shows selected synthetic project/camera and unavailable images, coverage, processing, construction progress and deviation. No percentages, fabricated results or fallback project data are presented. |
| FE-SCF-003 | German defaults; English and Turkish have identical nonempty centralized translation keys for all existing and future user-facing controls, pages, states and accessibility labels. Preference persists across reloads when storage is available; failures remain usable. Switching locale updates document metadata and locale-aware formatting, preserves page/project/camera/date/hour and does not refetch the catalog. |
| FE-SCF-004 | Synthetic project/camera selectors use the local REST catalog. Switching project clears camera selection and removes the previous project's camera choices. |
| FE-SCF-005 | Loading, empty, invalid-response and network-error states are distinguishable. Requests have a timeout, retry and unmount cancellation; failure cannot present a synthetic success fallback. |
| FE-SCF-006 | Local health/demo API, frontend type/build and component/client tests pass with no external runtime services or CDN assets. Browser discovery and actual Playwright execution are reported separately. |
| FE-SCF-007 | The comparison scaffold has independent A/B date and hour selectors, visible selections, two side-by-side empty image panels and 12:00 defaults. Changing A never changes B. Show the selected chronological range/calendar-day count and explicitly unknown dataset range; no option implies verified availability and no image request/results are fabricated. Preserve intent across navigation, language and theme changes. |

## Permanent appearance requirements

| ID | Acceptance criteria |
| --- | --- |
| FE-THM-001 | Provide Light, Dark and System with Light as the initial new-user default even on a dark OS. Persist the selected mode across reloads; reject corrupt stored modes and remain usable if browser storage is blocked. |
| FE-THM-002 | Header icon-only light/dark toggle and Settings Light/Dark/System select share state. A sun indicates the next Light action and a moon the next Dark action; localized accessible names/tooltips explain it without visible action text. System follows live OS/browser updates; explicit toggling overrides it, and listeners are removed on exit/unmount. Preserve native keyboard operation and a compact square target aligned with the language selector. |
| FE-THM-003 | All pages use one stylesheet with centralized semantic light/dark tokens for surfaces, text, borders, accent, hover/selection/focus, inputs/disabled controls, statuses and future tables/visualizations. Preserve the orange identity and accepted light layout. Test key text pairs at contrast ≥4.5:1 and focus against the surface at ≥3:1; manual browser/accessibility validation remains required. |

Dark surface targets are neutral charcoal: background `#212121`, sidebar `#181818`,
cards `#2B2B2B`, placeholders/hover `#333333`, borders `#424242`, text `#ECECEC` and
secondary text `#B4B4B4`. Strong input/focus borders and semantic status/accent colors
can differ for contrast. Do not introduce blue/navy surface undertones.

## Application pages

| ID | Page | Acceptance criteria |
| --- | --- | --- |
| FE-NAV-001 | Projektübersicht / dashboard | Show only authorized projects, their last verified capture and job/quality summaries with explicit empty/error states. |
| FE-NAV-002 | Projekt- und Kameraauswahl | Project change clears incompatible camera/image selections; two cameras with the same hour never share cached image results. |
| FE-NAV-003 | Datenimport | Select approved local sources/profile, show validation errors and create a job; repeated clicks do not create unintended duplicate imports. |
| FE-NAV-004 | Verarbeitung | Show job stage, processed/total/unknown counts, warnings, failure details and cancellation. Unknown totals show indeterminate progress rather than a false percentage. |
| FE-NAV-005 | Bildarchiv | Filter actual dataset revisions by camera/date/hour/verification state. Every thumbnail links to a stored frame ID, provenance and quality state. |
| FE-NAV-006 | Datenqualität und Prüfung | List missing/review-pending items separately. Manual corrections require evidence/reason; present conflicts and preserve previous decisions. |
| FE-NAV-007 | Bildvergleich | Implement FE-CMP-001–008 using stored frames; no generated sample images in production. |
| FE-NAV-008 | Berichte und Export | Show selected scope/revision, missing-data counts and export state; enforce authorization on both request and download. |
| FE-NAV-009 | Soll–Ist Gantt | Future schedule view distinguishes plan, observation and unknown evidence; show baseline/revision and link to provenance. Clearly label unavailable capability until implemented. |
| FE-NAV-010 | Einstellungen | Configure permitted camera/profile settings, language and access-sensitive actions with validation and version history. Changes must not silently mutate past dataset revisions. |

## Bildvergleich interaction

FE-SCF-007 now implements selection intent and empty panels. The real dataset
availability/retrieval, verified capture hours, zoom/slider and heatmap criteria
below remain future work; the existence of selectors does not satisfy those gates.
Date controls start empty and accept valid civil dates independently, including
reversed A/B order. The selected range is not an available dataset period. All 24
hour options are explicitly unverified reference slots, not known captures.

| ID | Acceptance criteria |
| --- | --- |
| FE-CMP-001 | Provide independent left/right calendar controls labeled Datum A and Datum B. Both select camera-local dates. Changing A must not reset B; keyboard input and calendar navigation work independently. |
| FE-CMP-002 | Query availability by project, camera, date range and dataset revision. Calendar dates distinguish verified images, no verified capture, review-pending images and mixed availability with text/icons as well as color. Network failure appears as unknown availability, never as missing data. |
| FE-CMP-003 | List available capture hours for each selected date with exact precision/offset when known. Default to 12:00. If noon is absent, show “12:00 fehlt” and labeled alternatives, for example “Alternative: 13:00”; the employee explicitly selects one. Do not fetch a nearest image under a noon label. |
| FE-CMP-004 | Fetch actual authorized image bytes by immutable frame ID and revision. Show selected date/hour, camera zone, verification state and source precision. A 404, unauthorized response or integrity error clears stale imagery and provides a recoverable error. |
| FE-CMP-005 | Render side-by-side images with synchronized zoom and pan using a documented coordinate mapping; reset zoom on image/dimension changes. Different resolutions or unregistered geometry produce a visible comparability notice rather than a claim of alignment. |
| FE-CMP-006 | Offer an accessible before/after slider with keyboard controls and a numeric position. Preserve original image aspect ratios; registered overlays identify transforms. Hide/disable geometric overlay when dimensions/registration are incompatible, with an explicit reason. |
| FE-CMP-007 | Repeated local DST hours list offsets or fold labels separately; ambiguous captures remain unverified. Rapid selection changes cancel/ignore stale requests so old frames cannot appear under a newly selected date. Test this with delayed responses. |
| FE-CMP-008 | Reserve a future heatmap toggle. Enable it only when validated results for the selected pair, ROI and method version exist. Show method, uncertainty and provenance; a missing result remains unavailable. |

## Proposed API contracts

Design only; routes, schemas and authentication details need approval before A/C.
The backend owns authorization and maps storage to opaque frame IDs. Clients never
receive or construct server filesystem paths.

| Request concept | Required response information |
| --- | --- |
| List projects/cameras | Authorized IDs, display names, camera zone and permissions |
| Create/import job | Job ID, validated profile/revision reference, status resource |
| Get/cancel job | State/stage, counters, cancellation outcome and sanitized errors |
| Calendar availability | Scoped date range/revision, expected slots, verified/pending/missing/out-of-window counts, zone and completeness indicator |
| List frames for a date | Slot, frame ID, selected revision, precision, offset/fold, quality, review state and collisions |
| Get frame metadata/content | Authorized immutable ID, hash, byte content/type, provenance summary and transform references |
| Review/export | Actor-authorized commands with expected review revision to prevent lost updates |

Proposed `/api/v1` resources nest under project/camera scope. Pagination and cache
keys include project, camera, revision and authorization context. Availability is
derived from manifests and configured expected windows, not guessed from filenames.
Unverified images may appear in an explicitly labeled review view; the verified
comparison defaults never silently promote them.

## Language and usability

Use centralized translation keys for every current and future user-facing feature:
German (`de`, default), English (`en`) and Turkish (`tr`) are mandatory. No external
translation services. Keep code/API identifiers in English. Format dates, times and
numbers through shared Intl helpers. Civil date selections remain ISO date strings
and hours remain integers; UTC is only a formatting anchor for civil values, not
an inferred capture instant. Actual future timestamps must use the camera zone,
prominently displayed. German
user-facing help is planned in [user-guide](../user-guide/README.md).

Formatting locales are explicit: `de-DE`, `en-US`, `tr-TR`. German/Turkish selected
date summaries use day/month/year order, English uses its configured month/day/year
convention. Date inputs carry language hints, but native placeholder/calendar chrome
can follow browser/OS locale. Retain native controls and clear localized summaries;
do not infer a date format from the placeholder or convert ISO civil state to local instants.

Calendar status, slider position, import progress and errors require accessible
names and screen-reader announcements. Test keyboard operation, focus recovery,
contrast and non-color indicators, plus loading, empty, missing, pending,
unauthorized and failed states in Vitest and Playwright with synthetic responses.
Manual baseline acceptance and current automated evidence are recorded separately
in the [UI refinement review](../planning/ui-refinement-review.md).


## Construction diary and daily Ist slice

| ID | Implemented behavior and verification boundary |
| --- | --- |
| FE-EVT-001 | Bautagebuch reads generated scoped runs, daily counts, candidates and manual events through REST; date/type/status filters, explicit empty/unavailable states and evidence details. |
| FE-EVT-002 | Terminplan uses a daily axis with simple weekly overview, confirmed-day milestones, hatched uncertainty intervals and unresolved observations; supplied manual activity bounds alone yield duration bars. Soll remains explicitly unavailable. |
| FE-EVT-003 | Evidence images use registered IDs, show available precision without fabricated midnight, and retain automatic/manual/review origin and decision history. Explicit reviewer/reason/day inputs append manual reviews. |
| FE-EVT-004 | Central DE/EN/TR strings, shared semantic tokens and existing providers preserve scope, comparison/date/hour and event filter intent across language/theme/navigation. Late review responses cannot replace another scope's view. |

Tests render actual synthetic pipeline output and persisted manual responses. A
live-HTTP jsdom case verifies real API-to-React review/milestone behavior; the
HTTP smoke separately verifies API/proxy/image/review wiring. Browser specs are
separate and require an approved installed browser. See [delivery evidence](../planning/construction-events-review.md).
The original eleven-page shell now has an added journal route; existing routes and
Bildvergleich semantics remain. Earlier scaffold acceptance receipts are historical.
