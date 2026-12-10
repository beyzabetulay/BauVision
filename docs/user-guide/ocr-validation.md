# User-operated independent OCR validation

This technical local workflow lets an authorized employee evaluate their private
camera images **without granting the coding agent access**. Do not send images,
private paths, labels or generated evidence to the agent. The commands below are
for you to execute in your own approved environment; they have not been run on company
data. Generated reports stay local. German employee help remains a later reviewed
documentation deliverable; this is an English technical operator guide.

## Prepare independent labels and configuration

1. Use the existing `.venv`, approved local Tesseract/language data and optional OCR
   dependencies. Nothing downloads automatically. Do not install system packages or
   access registries without IT/task approval.
2. Copy `configs/profiles/synthetic-ocr.toml` to an ignored
   `configs/profiles/camera.local.toml` **yourself**. Set your project/camera IDs, IANA
   zone, whole-hour capture interval, numeric date format, coded-image ROIs, strategies,
   whitelist/language and processing limits. Synthetic coordinates are not calibrated.
   No minute/second precision or non-whole-hour cadence is supported yet.
3. Keep your authorized PNG/JPEG inputs unchanged in your private directory. The
   runner resolves each CSV-relative name under the explicit input root and rejects
   absolute names, traversal/symlink escapes and unsupported file types. There is no
   recursive discovery or upload. Display orientation is ignored: use coded coordinates.
4. Create a UTF-8 CSV independently by inspecting authorized images yourself. Never
   generate labels from this OCR engine, filename guesses, PTS or neighboring dates.
   Numeric sample IDs must follow portable lowercase ID syntax; prefix numbers if useful.

Synthetic format example only:

```csv
sample_id,file,date,hour,weekday,capture_slot
example-one,day-a/image-001.png,2026-05-08,12,,manually-verified-event-one
example-repeat,day-a/image-002.png,2026-05-08,12,,manually-verified-event-one
example-two,night-b/image-003.png,2026-05-09,07,,manually-verified-event-two
```

Required columns: `sample_id,file`. Optional: `date,hour,weekday,capture_slot`.
Sample IDs are unique, 1–64 lowercase letters/digits/underscore/hyphen, excluding
Windows device names. Files are relative to the input root. Dates use the profile's
format; hours have exactly two digits; weekday labels require configured weekday
recognition. Blank labels mean unknown and are not scored. There is no inferred label.
`capture_slot` is an optional **trusted manual grouping label**, not a timestamp
derived by the runner. Group repeated frames from the same independently known capture
together. Distinguish DST folds using independent labels, or omit slot grouping if
the grouping cannot be trusted. Contradictory labels within one slot/field fail.

## Exact local commands

Run these yourself from the repository root in **Fedora/Fish**. No package install,
registry request or browser download is part of these commands. Use the already
approved `.venv`, local Tesseract/language data and optional OCR dependencies.

```fish
cp -n configs/profiles/synthetic-ocr.toml configs/profiles/camera.local.toml
cp -n configs/profiles/synthetic-validation.toml configs/profiles/validation.local.toml
git check-ignore configs/profiles/camera.local.toml configs/profiles/validation.local.toml
mkdir -p ground_truth results
read -l -P 'Authorized private image directory: ' OCR_INPUT_ROOT
read -l -P 'Independently labeled evaluation CSV: ' OCR_GROUND_TRUTH
read -l -P 'New ignored OCR report directory (must not exist): ' OCR_REPORT_DIR
set -l OCR_PROFILE configs/profiles/camera.local.toml
set -l VALIDATION_POLICY configs/profiles/validation.local.toml
```

Before running the benchmark, edit the two ignored files in your approved local
editor. `cp -n` preserves an existing local file; inspect it yourself rather than
assuming it is a fresh copy. Do not send its values or media to the coding agent.
Keep `schema_version = 2`, configure actual project/camera IDs, IANA timezone,
whole-hour cadence, numeric date format and **coded-image pixel** date/hour ROIs.
For each recognition strategy set whitelist/language/PSM and preprocessing, with
explicit crop/processed-pixel/attempt/process budgets. Leave runtime native language
provisioning with IT. All independent weekday tokens, if enabled, are Monday through
Sunday in order; never generate a weekday OCR token from the candidate date.

Run OCR recovery evaluation first, after independently preparing the CSV described
above (for example an ignored `ground_truth/evaluation.csv`).

```fish
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.timestamps.benchmark \
  --input-root "$OCR_INPUT_ROOT" \
  --profile "$OCR_PROFILE" \
  --ground-truth "$OCR_GROUND_TRUTH" \
  --output "$OCR_REPORT_DIR"
```

Choose a fresh ignored report directory (for example below repository `results/`).
Its parent directory must already exist.
The runner refuses existing output directories and never overwrites source images.
For all **configured** methods rather than bounded primary/fallback execution, use
a different new directory and append `--exhaustive`. Configure sufficient max_attempts
and frame_seconds explicitly; exhaustion remains an incomplete/failed recognition.
`--tesseract` can select an approved executable. Language data must already exist;
the profile chooses language, and the adapter verifies availability. Ctrl+C requests
cooperative cancellation, terminates the current OCR child and retains partial evidence.

For example, append this optional alternative to **your local profile** to compare
the pilot-inspired threshold strategy with grayscale/PSM-7 on hours, then use
`--exhaustive` and a fresh output directory:

```toml
[[recognition.fields.hour]]
name = "hour-gray-diagnostic"
psm = 7
whitelist = "0123456789"
language = "eng"
[recognition.fields.hour.preprocessing]
method = "grayscale"
scale = 4
```

This compares configured evidence; it does not select the method matching the labels.
Other supported method names and parameters are in the camera-profile specification.

For Windows PowerShell, use your separately approved Windows `.venv`, assign the same
four path variables locally with `Read-Host`, set `$env:PYTHONPATH = "$PWD/src"`, and run
`.\.venv\Scripts\python.exe -m baufortschritt.timestamps.benchmark --input-root $OCR_INPUT_ROOT --profile $OCR_PROFILE --ground-truth $OCR_GROUND_TRUTH --output $OCR_REPORT_DIR`.
Windows execution is documented, **not verified** here.

## Reports and interpretation

- `evidence.jsonl`: per-image attempts/candidates/errors, raw TSV/text, confidence,
  ROI/recipe/engine/profile/frame provenance. Records identify sample IDs, not private
  source paths or filenames. It may still contain confidential OCR text: keep local.
- `summary.json`: per-method exact-match and valid-but-incorrect counts; per-field
  labeled/processed/recoverable frames; explicit missing/unreadable inputs and partial
  state; supplied unique-slot recovery; attempt and duration statistics.
- `configuration.json`: effective profile/settings. Summary records profile and
  ground-truth digests, engine/image-library versions; individual responses record
  Tesseract version. No automatic upload or general-log OCR payloads.

Per-field labeled-frame denominators include requested unreadable images; processed
counts are separate. Per-method labeled_attempts count actual attempts only, so compare
coverage too. Potential recovery means **some** method produced the label, even if
other methods disagreed. It is not a fixed automatic policy's accuracy. Unique-slot
recovery counts each supplied slot/field once, including missing images in requested
denominators; it does not prove grouping correctness. Blank slots are not inferred.
Without `--validation-policy`, the runner has no selection policy. The legacy
`automatic_recognition_accuracy` remains null in both modes; explicit policy counts
appear separately under `validation`, as described below.
Exact matches compare parsed field values with independently parsed labels, not raw
TSV layout/outer whitespace. Raw evidence is retained for separate OCR-text review.
Processing-time min/mean/max describe processed frames; overall duration also includes
input errors/evaluation overhead. Skipped/unreadable inputs are explicitly counted.

Ground truth scores only returned recognition and validation decisions, never
generates, repairs, chooses or promotes candidates. In native synthetic dark text, two PSMs agreed on a valid wrong
hour; a grayscale diagnostic recovered the correct candidate. Agreement and confidence
are not independent verification. PSM 8 and 13 share Tesseract.

Keep calibration and held-out evaluation separate by camera/date/capture event.
Cover independent months, daylight/nighttime, overlay shifts, blur, compression and
ambiguous/incorrect-but-valid text. Keep repeated frames in the same split/group.
Do not tune against held-out labels or present the one-day 19/19 pilot (12 unique
hours) as production accuracy. Recognition itself does not validate timestamps; the separate validation policy
provides provisional decisions. Neither layer publishes a dataset.

CSV is bounded to 8 MiB/100,000 rows, encoded images to 32 MiB and decoded images
to 16 million pixels; configured crop/attempt/process limits apply afterward. Native
image parsing can allocate before post-decode checks: synthetic success is not a
security guarantee for arbitrary hostile media. Failures/interruption can leave partial
diagnostic files, never a published dataset. Exit codes: 0 completed, 1 partial/error/
cancelled run, 2 configuration/input/output failure. Review state and errors explicitly.


## Evaluate a frozen validation policy separately — Fedora/Fish

First leave `acceptance = "review_only"` in `validation.local.toml`. This is the safe
default and should report no automatic acceptances. To **evaluate** the experimental
alternative after development calibration, explicitly set:

```toml
version = "conservative-v1"
acceptance = "provisional_consistency"
precision = "hour"
# Synthetic examples only: replace bounds yourself with independently known
# authorized camera operating dates, never bounds mined from evaluation labels.
expected_start = 2026-01-01
expected_end = 2026-12-31
cadence_anchor_hour = 0
max_candidates = 64
context_sources = 16
```

Both inclusive date bounds are required by the experimental mode. Select the cadence
anchor from independently known camera scheduling configuration. Validation supports
60/120/180/240/360/480/720/1440-minute civil schedules; other intervals/precision fail.
The current UTC-hour slot mapping also explicitly rejects partial-hour timezone
offsets/transitions; see the architecture specification. Do not change settings to
force a failing fixture into acceptance without independent operational evidence.

Experimental automatic acceptance also requires **independently OCR'd weekday**.
If the camera has no weekday overlay, leave weekday recognition absent: candidates
will remain in review. Do not infer this field from labels or neighboring frames.
If an overlay exists, add `[timestamp_regions.weekday]` with its actual coded ROI,
set seven `recognition.weekday_tokens` in Monday-to-Sunday order, and add at least
two `[[recognition.fields.weekday]]` strategies, each with its own preprocessing table.
These are separate top-level TOML tables; do not accidentally nest weekday settings
inside an earlier preprocessing table. An example strategy structure (duplicate with
a different unique name/approved recipe to satisfy minimum attempts):

```toml
[[recognition.fields.weekday]]
name = "weekday-gray"
psm = 7
whitelist = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
language = "eng"
[recognition.fields.weekday.preprocessing]
method = "grayscale"
scale = 4
```

Configure ROI and text language/tokens yourself from the authorized camera overlay.
Do not paste demonstration geometry over an actual camera profile. Minimum evidence
budgets must cover every configured field. A weekday checks the **date**, not the hour;
a valid-looking wrong hour can still be automatically accepted by this experimental
policy. It is not approved production reliability or calibrated correctness probability.

Freeze the development profile/strategy set/policy before touching the untouched
independent evaluation set. Keep a separate development CSV/root and report directory;
never tune on evaluation outcomes and then reuse that set as independent evidence.
Split by capture event and preferably camera/date/lighting conditions. Keep repeats
and all DST-fold observations from the same event in the same split. Record tool,
profile/policy and ground-truth digests locally with the reports.

Use a new report directory for each frozen policy:

```fish
read -l -P 'New ignored validation report directory (must not exist): ' VALIDATION_REPORT_DIR
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.timestamps.benchmark \
  --input-root "$OCR_INPUT_ROOT" \
  --profile "$OCR_PROFILE" \
  --ground-truth "$OCR_GROUND_TRUTH" \
  --validation-policy "$VALIDATION_POLICY" \
  --output "$VALIDATION_REPORT_DIR"
.venv/bin/python -m json.tool "$VALIDATION_REPORT_DIR/summary.json"
```

`--exhaustive` is an explicit development diagnostic; do not compare a policy run in
primary/fallback mode against a recovery run with different settings as if they were
identical. The effective profile digest changes when exhaustive mode is selected.
The still-image benchmark evaluates frame policy only; CSV ordering/grouping labels
are never used to assert source chronology. Temporal behavior is tested separately.

Extra outputs: `decisions.jsonl` preserves original evidence, every assessment/check
and decision revision; `validation-policy.json` preserves the effective policy. These
reports may contain confidential OCR/profile/review information and remain local.
No automatic upload or Git staging occurs. Do not share reports with the agent.

Interpret `summary.json` using these separate denominators:

| Metric | Interpretation |
| --- | --- |
| per_method exact_matches / labeled_attempts | Parsed field exact matches per actual OCR attempt; compare coverage too |
| per_method valid_but_incorrect | Plausible parsed date/hour/weekday that disagrees with independent label |
| per_field potential_recovery_frames | Any candidate recovers a field label, even amidst conflicting wrong candidates; not automatic selection accuracy |
| conflicting_fields | Multiple distinct recognized values, including candidates the policy cannot safely choose |
| validation validated/rejected/unrecognized/review_required | Policy dispositions for processed frames, including unlabeled ones; not accuracy |
| validation labeled_requested_frames | Requested rows with both date/hour labels, including unreadable/unprocessed inputs |
| validation labeled_processed_frames | Processed rows with both date/hour labels |
| validation accepted_labeled_frames | Automatically accepted processed frames with both labels |
| validation exact_accepted_frames | Accepted civil date/hour equals both independent labels |
| validation valid_wrong_accepted_frames | Accepted civil date/hour disagrees with at least one label; a false acceptance |
| validation unique_labeled_slots | Requested manually grouped events with both labels, including unreadable events |
| validation accepted_labeled_slots | Group has at least one accepted labeled frame, counted once |
| validation exact_accepted_slots | Group has an exact accepted frame and no wrong accepted frame |
| validation valid_wrong_accepted_slots | Any accepted frame in the group is wrong; repeated correct frames cannot hide it |
| validation review_required_slots | Group has at least one reviewed frame; can overlap accepted groups |
| validation unprocessed_slots | Requested labeled group had no processed policy outcome |

Acceptance precision on this evaluated set is exact_accepted_frames divided by
accepted_labeled_frames; automatic acceptance coverage is accepted_labeled_frames
divided by labeled_requested_frames. Report both, errors/unprocessed inputs and the
analogous grouped-event figures. A zero denominator is **undefined**, never 100%.
Use event-weighted figures to avoid inflating reliability with repeated frames.
Civil date/hour scoring does not measure DST fold or exact UTC capture accuracy:
`fold_accuracy` remains null. Group labels must distinguish independently known folds;
a supplied grouping label cannot resolve a runtime fold.

Counts describe only the supplied independent evaluation set. Review-only returning
zero false acceptances is not evidence that OCR is accurate: it accepts nothing.
Do not claim production accuracy from synthetic fixtures or the old one-day pilot.
Independent company-data evaluation and approval remain mandatory before relying on
any automatic policy for real dataset publication. No dataset-storage implementation
or publication operation is included in this feature.
