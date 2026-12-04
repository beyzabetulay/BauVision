# Foundation closure

Starting foundation tip: `791134d`; main before closure: `207835e`.
The current user explicitly authorizes only the verified local fast-forward of
`chore/project-foundation` into main, followed by a new `feat/source-inventory`
branch from updated main. Keep the foundation branch; do not merge source inventory,
push, change remotes, rewrite history or create a release tag.

## User acceptance, separate from automation

The user accepts the overall visual layout, dark theme and observed calendar-based
Bildvergleich structure. Earlier user feedback confirmed local API connectivity,
all eleven pages, German default, language switching and scope selection. This is
user-supplied manual baseline evidence, not agent browser automation or manual
acceptance of the final icon/palette changes.

## Final UI changes

The 44×44 header button has only a local decorative SVG: sun for the next Light
action, moon for the next Dark action. Localized accessible names and tooltips in
DE/EN/TR remain descriptive; Enter activates it. Settings retains full System mode
and shares the same persistent preference. No icon dependency was added.

Dark surfaces now use the requested neutral charcoal tokens, with distinct sidebar,
cards and placeholders. Orange branding and status semantics remain; Light is
unchanged. Contrast checks cover key text/status pairs and focus, not full WCAG.

Native date placeholders are browser/OS presentation. Inputs carry language hints;
selected summaries consistently use de-DE/tr-TR day/month/year and en-US English
order. ISO civil values and independent A/B hour/date selections remain unchanged;
there are no dataset availability claims or image/analysis requests.

## Independently executed merge-gate checks

| Command | Result |
| --- | --- |
| `.venv/bin/python -m pytest` | 68 passed in 1.24s, including architecture-boundary tests |
| `npm test` (`frontend/`) | 36 passed, six files, 4.07s total |
| `npm run typecheck` (`frontend/`) | Passed |
| `npm run build` (`frontend/`) | Passed, 48 modules; Vite 1.16s |
| `.venv/bin/python backend/tests/smoke_local.py` | First sandbox invocation failed with listen EPERM; narrowly approved local HTTP/proxy repeat passed |

Translation parity, localized icon labels/tooltips, decorative SVG semantics, keyboard
activation, preference persistence/System events, calendar/scope preservation and
the exact charcoal surfaces are covered. Ignore, staged-content, requirement/link,
ancestry and clean-index gates are inspected before the actual merge. Successful
merge/new feature base hashes are recorded after those Git operations, not invented here.

No repository-local Playwright browser is available, and browser installation has
not been approved. Actual browser execution is skipped; prior discovery does not
count as browser execution. Windows, native calendar chrome and full manual
accessibility/visual acceptance remain non-blocking foundation limitations. The
fixed-port smoke proves served local responses, not exclusive new-server ownership.

## Closure meaning

Foundation completion means a reviewed, tested development base. Authentication,
project authorization, real-data processing, storage, database and production hosting
are not implemented or approved. Source inventory starts only after the clean
verified fast-forward, on a distinct branch from the resulting main commit.
