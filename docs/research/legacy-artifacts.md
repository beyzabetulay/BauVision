# Preserved local research originals

The five previously untracked originals were reviewed as source during construction-
event consolidation. No real images, videos, private labels files or experiment
outputs were opened or run. All five original SHA-256 values were checked unchanged
against the preceding delivery and remain untracked. Exact rooted entries in this
checkout's `.git/info/exclude` preserve a clean status without deleting user work.
These local exclusions are not distributed as application dependency instructions.

| Original | Classification and treatment |
| --- | --- |
| `requirements.txt` | Historical local research environment snapshot (plotting/scientific/image stack). Safe as a dependency list, but obsolete as an application installation contract. Preserved unchanged, exact local exclusion; maintained contracts are `pyproject.toml`/`requirements-dev.lock`/npm lock. No competing install instructions added. |
| `experiments/02_image_quality/create_validation_sheet.py` | Historically useful research source, superseded by maintained configurable evaluation. Fixed overlay geometry/contact-sheet assumptions and input-adjacent writes; preserve unchanged as local-only, not production/test discovery. |
| `experiments/02_image_quality/ocr_benchmark.py` | Historical local OCR exploration, superseded by engine benchmark. Fixed crop/native-process assumptions and no bounded error/timeout lifecycle; preserve unchanged with exact exclusion. |
| `experiments/02_image_quality/ocr_split_benchmark.py` | Historical separate-field ROI exploration with fixed coordinates and selected diagnostic writes; no approved general-purpose interface. Preserve unchanged with exact exclusion. |
| `experiments/02_image_quality/ocr_hour_benchmark.py` | Local-only sensitive research source: embedded pilot reference labels and sample-specific scoring assumptions. Do not publish or copy those labels into tests/docs. Preserve unchanged with exact exclusion. |

No original was sanitized in place, deleted, staged or executed. No broad ignore of
`experiments/` was added. Future useful general-purpose research code can be reviewed
and committed separately; finding no credential patterns is insufficient permission
to publish labels/experimental assumptions. None of these five files occurs in the
reviewed reachable Git history. Generated artifacts/media/private configuration use
the repository's general ignore rules; local exceptions alone are not data security.

The limited inspection found no external processing behavior or credential/private-
absolute-path literals in these five sources. This is a source review, not an audit
of their historical inputs or outputs. No such input/output access is authorized.
