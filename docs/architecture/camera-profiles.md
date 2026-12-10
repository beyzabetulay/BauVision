# Camera profiles: schemas 1 and 2

Profiles are explicitly selected TOML, bounded to 64 KiB, immutable after loading,
and independent of web/database/image packages. Unknown keys fail. Commit only
synthetic profiles; actual settings belong in ignored `configs/profiles/*.local.toml`.
See [synthetic-ocr.toml](../../configs/profiles/synthetic-ocr.toml) for a complete
schema-2 example. Its coordinates are demonstration geometry, not company calibration.

Schema 1 remains the configuration/inventory/decoding contract: project/camera IDs,
IANA timezone, capture_interval_minutes (1–1440), daily_reference_hour, numeric
timestamp_formats and independent date/hour rectangles. Schema-1 logical profile
hashes retain their prior canonical representation; new None defaults are excluded.
Schema 1 cannot request OCR implicitly. Existing source registration identities are
not silently reinterpreted as schema 2.

Schema 2 retains those fields and adds required `recognition`, plus optional
`timestamp_regions.weekday`. A weekday region and weekday strategy group must occur
together. Date/hour remain required; full_time/minute/second regions are rejected,
not silently ignored. Origins are nonnegative, dimensions positive, and actual frame
bounds must fit exactly. There is no clamping/resizing of invalid coordinates.

## Recognition settings

| Setting | Contract |
| --- | --- |
| precision | Only `hour` implemented. Minutes/seconds/exact capture instants are unsupported and rejected |
| capture_interval_minutes | For schema 2, a positive whole-hour multiple up to 1440: 60, 120, etc. Cadences such as 30 or 90 explicitly fail; there is no silent hourly slot assignment |
| date_format | Independent numeric date format using existing directive grammar, exactly year/month/day; examples `%Y-%m-%d`, `%d.%m.%Y`. No time/offset/locale directives |
| timezone | Existing portable IANA validation; used by the separate validation layer, never used to invent an OCR date/time |
| mode | `primary_fallback` or explicitly requested `exhaustive` |
| minimum_attempts | 2–8 per field; every field must provide at least this many strategies |
| fields | Unique `date`, `hour`, optionally `weekday`; each contains 2–8 ordered strategies |
| weekday_tokens | Seven unique alphabetic configured spellings, in Monday-to-Sunday order. OCR matches these case-insensitively; no weekday is derived from date |

Each `[[recognition.fields.date]]` / `.hour` / `.weekday` entry has a unique portable
`name`, PSM 3–13, nonempty printable character `whitelist`, language such as `eng`
or an explicitly installed combination, and required `preprocessing` table.
The first entry is primary. Remaining ordered entries provide corroborating/fallback
evidence; PSM 8 and PSM 13 remain correlated use of the same OCR engine.

## Preprocessing and limits

Preprocessing has method `grayscale`, `cubic`, `clahe`, `adaptive_gaussian` or `blackhat`.
All methods may prefix bicubic `scale` 1–8. Parameters: odd `block_size` 3–255,
finite `constant` −255–255, positive `clip_limit` 0.01–100, `tile_size` 1–64 and odd
`kernel_size` 3–255. Defaults are explicit dataclass settings; the example records
the pilot-inspired 4×/cubic/adaptive Gaussian/block 31/C 7/PSM 8 and 13 recipe.
CLAHE/blackhat/adaptive sizes must fit the processed crop; inappropriate sizes fail.
Raw grayscale is obtained from RGB using COLOR_RGB2GRAY, never BGR assumptions.

`[recognition.limits]` controls:

| Field | Default / maximum |
| --- | --- |
| timeout_seconds | 5 / 3600 per native invocation, including tool/language discovery |
| frame_seconds | 30 / 3600 cooperative total recognition time per frame |
| max_attempts | 12 / 24 total field attempts per frame |
| max_roi_pixels | 1,000,000 / 16,000,000 before upscaling |
| max_processed_pixels | 16,000,000 / 64,000,000 after upscaling |
| max_output_bytes | 1 MiB / 8 MiB stdout per native invocation; stderr is drained/discarded with cap min(this limit, 16 KiB) |

Budgets must at least permit minimum field evidence. Exhaustive mode executes every
configured strategy only within the explicit budget; exhaustion returns incomplete
evidence and failure, never silently skipped methods presented as a complete run.
Native image allocation and a running OpenCV call are not hard process quotas.

CameraProfileReference hashes canonical effective settings/schema/associations,
including OCR parameters. Executable path belongs to trusted runtime adapter config,
not camera source code. Tesseract language data/provisioning are local IT decisions;
there are no automatic downloads. Config changes require a new profile reference.
Date/hour candidates remain independent fields and never become verified camera
timestamps merely because configuration, syntax or PSM agreement passes.

## Separate validation policy

Camera schemas and canonical recognition hashes remain unchanged by validation.
A separate bounded TOML [synthetic policy](../../configs/profiles/synthetic-validation.toml)
records `version = "conservative-v1"`, `acceptance = "review_only"` (default) or
explicit experimental `"provisional_consistency"`, precision `"hour"`,
`cadence_anchor_hour`, candidate/context caps and optional inclusive `expected_start`/
`expected_end` TOML dates (both or neither). Automatic consistency acceptance requires
both bounds and independently recognized weekday evidence. Actual per-camera policies
belong in ignored `*.local.toml` files; the caller explicitly binds a camera/profile
and source registration to the selected policy. Every decision records both digests.

Validation v1 supports daily civil-hour lattices: intervals 60, 120, 180, 240, 360,
480, 720 or 1440 minutes, anchored at the configured civil hour. Unsupported intervals
fail even if recognition can generate evidence at another whole-hour cadence. No
phase comes from the daily reference hour. No current project dates/ROIs are embedded.
See [validation](timestamp-validation.md) for experimental acceptance and zone limits.


## Construction detector configuration

`configs/events/synthetic-crane.toml` is a separate schema-1 detector example,
not a camera OCR schema change. It configures normalized ROI/HSV/density/bands/
visibility features. `synthetic-operator.toml` binds scoped authorized image roots
and local result storage. Copy to ignored `*.local.toml` for user-operated private
configuration. Only synthetic configurations are tracked. Reviewed construction
dates may be day-only, optional hour or reliable supplied exact time; this does not
alter existing OCR hour-only precision/profile hashes. See [event specification](construction-events.md).
