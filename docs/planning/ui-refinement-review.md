# Foundation UI refinement review

Branch: `chore/project-foundation`. Starting commit: `01d13bf`.
Scope: English localization, shared application preferences, semantic themes and an
interactive comparison scaffold. No processing, dataset import, OCR, image retrieval,
analysis, authentication or infrastructure feature was started. No dependencies or
external services were added. The accepted layout/navigation/architecture remain.

## Manual baseline acceptance (user supplied)

The user reported manually verifying the earlier delivery:

- Backend health responds and the frontend connects to the local API.
- Dashboard renders and all eleven navigation entries open their pages.
- German defaults; German/Turkish switching and project/camera selection work.
- The general layout and visual design are acceptable.

This feedback is evidence about the pre-refinement UI. It is not a new independent
manual test by the agent, browser automation, or acceptance of the English/theme/
comparison changes below. No new visual acceptance or screenshot was fabricated.

## Source findings and implementation

Bildvergleich was routed to `PlannedPage`, containing only the unavailable-function
placeholder and noon-reference note. There were no date/hour controls elsewhere.

It now exposes two independent native date inputs, two independently selectable
0–23 reference hours (both default 12:00), visible formatted selections and two empty
side-by-side image panels. Date inputs initially stay empty. The page shows the
chosen chronological span/inclusive calendar-day count separately from the unknown
available dataset period. Selecting A after B does not reorder either input. All
hour options remain explicitly unverified; no images or analysis are invented and
the only existing application request remains the synthetic catalog.

`ComparisonSelection` holds ISO civil date strings and numeric hours in the existing
workspace state above route components. These records can later drive authorized
manifest-backed availability/retrieval, but presently express user intent only.
UTC is a formatting anchor for civil values, not an actual capture timestamp or
assumed camera zone. Actual dataset availability, offsets/DST ambiguity, stored
images, synchronized zoom, comparison slider and change heatmaps remain future work.

German (`de`, default), English (`en`) and Turkish (`tr`) now share typed centralized
resources and identical nonempty translation paths. Existing stored `de`/`tr`
preferences remain valid; English also persists. Document language/title and shared
Intl date/hour/number formatting follow the selected locale. Future features must
provide all three languages, including statuses and accessibility labels.

`ThemeProvider` shares Light/Dark/System state across the header and Settings.
Light is the new-user default even on a dark OS. System listens to media-query
changes; the quick toggle chooses the opposite resolved theme explicitly. Leaving
System/unmounting removes the listener. Invalid stored modes fall back to Light;
storage failure leaves usable session-only preferences and a localized notice.
One component stylesheet uses semantic tokens for both palettes, preserving the
orange identity. Native input color schemes also follow the resolved theme.

Settings now configures only language and appearance. Theme/locale changes never
key/remount workspace selections. Project/camera/date/hour intent remains in memory
across navigation and preference changes; only language/theme survive reloads.
Native calendar popup presentation still depends on browser/OS capabilities;
visible selected-value summaries use the application locale.

## Requirement traceability

- Updated existing FR-APP-005, FE-SCF-003 and NFR-I18N-001 for mandatory DE/EN/TR.
- Added FE-SCF-007 for honest interactive comparison intent/empty panels.
- Added FE-THM-001/002/003 for persisted modes, System/header/Settings behavior and
  shared semantic palettes; NFR-UX-002 records permanent appearance/contrast gates.
- Preserved all earlier requirement IDs and existing real-dataset comparison gates.
  Selectors alone do not satisfy stored-image, verified-hour or analysis requirements.
- Updated active architecture, agent rules, README/changelog, workflow, roadmap and
  environment/help documentation. Older foundation evidence is explicitly a snapshot.

## Automated evidence (executed independently)

| Command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` (root) | **68 passed in 0.96s**, no warnings/failures |
| `npm test` (`frontend/`) | **32 passed**, 6 files, 2.99s total |
| `npm run typecheck` (`frontend/`) | Passed, exit 0 |
| `npm run build` (`frontend/`) | TypeScript + Vite passed; 48 modules, Vite build 995ms |
| `.venv/bin/python backend/tests/smoke_local.py` (root) | Sandbox attempt failed (`listen EPERM`); narrowly approved local HTTP/proxy repeat passed, exit 0 |
| `npm run test:e2e -- --list` (`frontend/`) | 1 expanded integration spec discovered, exit 0; **not browser execution** |

Tests cover German/Light defaults, all three languages, translation completeness,
locale/theme persistence, invalid stored preferences, storage failure, metadata,
formatting, System events and listener cleanup, keyboard toggling, header/Settings
synchronization, independent dates/hours, reversed/cleared dates and preservation
of scope/date/hour through language/theme/route changes. Existing navigation, API
connection/error/empty states, timeout/cancellation and malformed-response tests pass.

Palette checks enforce equal semantic keys and contrast for primary/secondary text,
inputs, buttons, selected/status pairs (≥4.5:1) and focus against the surface (≥3:1).
They do not certify every rendered state, native popup or full WCAG compliance.

Repository audit passed for **86 maintained files**, **42 valid local Markdown
links** and **91 unique requirement definitions**, preserving all 86 earlier IDs.
All 30 semantic tokens referenced by component CSS are declared; palette literals
reside only in the token file. Whitespace/final-newline and limited common secret
marker checks passed. The four research-script hashes match the earlier preserved
versions; those scripts remain outside every staging list.

## Browser and smoke limitations

Repository-local Playwright Chromium and hermetic browser directory checks found no
available browser. No browser installation was approved, so no download was attempted.
The expanded Playwright scenario was discovered/typechecked but **browser execution
was skipped**. No global browser cache or unrelated directory was inspected.

The unchanged fixed-port smoke verifies local backend health, Vite HTML and proxied
synthetic catalog responses. It provides HTTP/proxy evidence, not UI rendering or
exclusive fresh-server startup proof when those ports already serve the local app.
Its generated logs/caches/build outputs remain ignored. No user server was stopped.
Windows execution, manual theme/calendar visual acceptance and screen-reader testing
remain outstanding. Baseline manual acceptance above is not extended to these gates.

## Git and confidentiality

Explicitly reviewed file paths are staged in logical localization, theme foundation,
comparison/wiring, test and documentation commits. Staged diffs/whitespace and final
state are inspected; actual commit hashes are reported from the final local log.
No amend, history rewrite, merge, remote change or push is authorized/performed.

The four existing research scripts and original `requirements.txt` remain untouched
and intentionally untracked. No private project directory, company media, schedules,
IFC files or analysis output was accessed. All application/test inputs are synthetic.
No registry access, translation API, cloud/storage or telemetry service was used.

Stop after this refinement. `feat/source-inventory` and all processing work require
separate authorization.

## File inventory

Created (11):

```text
docs/planning/ui-refinement-review.md
frontend/src/components/ThemeControl.tsx
frontend/src/locales/en/index.ts
frontend/src/locales/format.ts
frontend/src/pages/Comparison.tsx
frontend/src/pages/Settings.tsx
frontend/src/theme/index.tsx
frontend/src/theme/tokens.css
frontend/tests/comparison.test.tsx
frontend/tests/preferences.test.tsx
frontend/tests/theme-tokens.test.ts
```

Modified (25):

```text
.env.example
AGENTS.md
CHANGELOG.md
README.md
docs/architecture/system.md
docs/planning/development-workflow.md
docs/planning/foundation-completion-review.md
docs/planning/roadmap.md
docs/requirements/frontend.md
docs/requirements/functional.md
docs/requirements/non-functional.md
docs/user-guide/README.md
frontend/index.html
frontend/package.json
frontend/src/App.tsx
frontend/src/layouts/AppShell.tsx
frontend/src/locales/de/index.ts
frontend/src/locales/index.tsx
frontend/src/locales/tr/index.ts
frontend/src/pages/PlannedPage.tsx
frontend/src/styles.css
frontend/src/types/application.ts
frontend/tests/App.test.tsx
frontend/tests/e2e/application.spec.ts
frontend/tests/setup.ts
```
