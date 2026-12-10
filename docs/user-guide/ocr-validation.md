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

Run these yourself from the repository root in Bash. Prompts keep private paths out
of this conversation; no command is sent to an external processing service.

```bash
read -r -p "Authorized private image directory: " OCR_INPUT_ROOT
read -r -p "Your ignored schema-2 camera profile: " OCR_PROFILE
read -r -p "Your independently labeled CSV: " OCR_GROUND_TRUTH
read -r -p "New local report directory (must not exist): " OCR_REPORT_DIR

PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.timestamps.benchmark \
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
The runner has no selection policy: automatic_recognition_accuracy remains null.
Exact matches compare parsed field values with independently parsed labels, not raw
TSV layout/outer whitespace. Raw evidence is retained for separate OCR-text review.
Processing-time min/mean/max describe processed frames; overall duration also includes
input errors/evaluation overhead. Skipped/unreadable inputs are explicitly counted.

Ground truth is used only after recognition, never to generate, repair, choose or
promote candidates. In native synthetic dark text, two PSMs agreed on a valid wrong
hour; a grayscale diagnostic recovered the correct candidate. Agreement and confidence
are not independent verification. PSM 8 and 13 share Tesseract.

Keep calibration and held-out evaluation separate by camera/date/capture event.
Cover independent months, daylight/nighttime, overlay shifts, blur, compression and
ambiguous/incorrect-but-valid text. Keep repeated frames in the same split/group.
Do not tune against held-out labels or present the one-day 19/19 pilot (12 unique
hours) as production accuracy. This feature does not validate or publish timestamps.

CSV is bounded to 8 MiB/100,000 rows, encoded images to 32 MiB and decoded images
to 16 million pixels; configured crop/attempt/process limits apply afterward. Native
image parsing can allocate before post-decode checks: synthetic success is not a
security guarantee for arbitrary hostile media. Failures/interruption can leave partial
diagnostic files, never a published dataset. Exit codes: 0 completed, 1 partial/error/
cancelled run, 2 configuration/input/output failure. Review state and errors explicitly.
