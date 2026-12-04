# Frontend requirements and employee workflows

The frontend is a core product deliverable. A local shell now implements navigation,
synthetic selections, honest placeholders and German/Turkish switching. Business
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
| FE-SCF-003 | German defaults, Turkish has matching centralized resources, language preference persists when storage is available and storage failure remains usable. Switching languages preserves page/project/camera and does not refetch the catalog. |
| FE-SCF-004 | Synthetic project/camera selectors use the local REST catalog. Switching project clears camera selection and removes the previous project's camera choices. |
| FE-SCF-005 | Loading, empty, invalid-response and network-error states are distinguishable. Requests have a timeout, retry and unmount cancellation; failure cannot present a synthetic success fallback. |
| FE-SCF-006 | Local health/demo API, frontend type/build and component/client tests pass with no external runtime services or CDN assets. Browser discovery and actual Playwright execution are reported separately. |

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

Use translation keys from the first UI implementation, with `de` as default and
`tr` as additional supported language. Keep code/API identifiers in English. Format
dates/times by locale but use the camera time zone, prominently displayed. German
user-facing help is planned in [user-guide](../user-guide/README.md).

Calendar status, slider position, import progress and errors require accessible
names and screen-reader announcements. Test keyboard operation, focus recovery,
contrast and non-color indicators, plus loading, empty, missing, pending,
unauthorized and failed states in Vitest and Playwright with synthetic responses.
