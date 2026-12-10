# Construction event workflow — Fedora/Fish

Run from the repository root with the existing `.venv` and `frontend/node_modules`.
Commands below use local processing only. Development agents use synthetic inputs;
the operator alone selects approved company data. No video re-extraction, archive
copy, OCR campaign, cloud API, model download or code modification is necessary.
Use `micro` for local edits. Do not send private inputs, labels, paths or reports to
the coding agent. Generated results and diagnostics remain sensitive local files.

## Reproduce the synthetic demonstration

Use a new directory; existing output is deliberately refused:

```fish
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli demo \
  --output .build-tmp/crane-demo
```

This generates seven tiny synthetic images/index/date mappings and runs the actual
HSV detector, temporal rule, daily aggregation and result store. Expected semantic
output: one review-required crane-mast appearance candidate, interval January 1–4,
2030; six observed days; low-visibility UNKNOWN images; three independent positive
supports. A duplicate positive and repeated dark image reuse cached features.
Dates are synthetic, unrelated to any construction project. Actual durations vary.

Start the backend in this terminal (loopback only):

```fish
env PYTHONPATH="$PWD/src" \
  BAUFORTSCHRITT_LOCAL_CONFIG="$PWD/.build-tmp/crane-demo/operator.local.toml" \
  .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another terminal, from the repository root:

```fish
cd frontend
npm run dev
```

Open `http://127.0.0.1:5173`. Select Beispielprojekt A / Beispielkamera 1.
Open **Bautagebuch**, select **Kranturm erstmals sichtbar**, inspect dates, previous/
next images, measured features and history. **Terminplan** shows the same event as
an uncertainty interval on a daily scale. Soll is unavailable. Language/theme
changes preserve selections. Date-only images show no invented 00:00 capture.

To inspect one synthetic image diagnostically, from the repository root:

```fish
set -l image_id (env PYTHONPATH="$PWD/src" .venv/bin/python -c \
  'from pathlib import Path; from baufortschritt.events.storage import ResultStore; print(ResultStore(Path(".build-tmp/crane-demo/results")).load("synthetic-demo")["observations"][2]["image"]["image_id"])')
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli diagnose \
  --results .build-tmp/crane-demo/results --run-id synthetic-demo --image-id "$image_id" \
  --archive-root .build-tmp/crane-demo/archive --config .build-tmp/crane-demo/detector.toml \
  --output .build-tmp/crane-demo/diagnostic-selected
```

Open `roi-overlay.png`, `red-mask.png`, `band-support.png` and `features.json` in that
output directory using your normal local viewer/`micro`. The master archive is
unchanged. Repeat diagnostics with another **new** output directory.

## Select an authorized archive and reviewed dates

Do this yourself, after company approval. The prompts avoid putting private paths
in shared documentation. Keep the same Fish terminal for the following commands:

```fish
read -l -P 'Authorized image root (matching CSV relative filenames): ' archive_root
read -l -P 'Existing frame_index.csv (Enter for a subset without frame index): ' frame_index
read -l -P 'Existing independently reviewed date CSV or evaluation CSV: ' date_input
read -l -P 'Camera IANA timezone: ' camera_zone
mkdir -p ground_truth results
cp -n configs/events/synthetic-crane.toml configs/events/crane.local.toml
cp -n configs/events/synthetic-operator.toml configs/events/operator.local.toml
git check-ignore configs/events/crane.local.toml configs/events/operator.local.toml
micro configs/events/crane.local.toml
```

The existing archive format is:

```text
archive/
  images/frame_00000001.png
  images/frame_00000002.png
  frame_index.csv
```

```csv
frame_id,filename,pts,time_base_num,time_base_den,pts_seconds,width,height
```

If `filename` includes `images/`, choose the containing archive as image root. If
the index uses basenames only, choose its `images/` directory instead. Date mappings
must use the **same relative names**. PNG/JPEG only, no absolute/drive/traversal or
escaping symlink references. Coded dimensions/orientation must match; no implicit
EXIF rotation. The index's original frame IDs, dimensions, PTS and time bases survive.
Media PTS does not establish a calendar date.

Two ways to supply dates:

1. Use a reviewed operational CSV directly, with header
   `image_ref,date,review_reference` and ISO dates `YYYY-MM-DD`. Additional columns
   may be `hour,exact_timestamp,capture_group,visibility_reviewed,source_order,unresolved_candidate`.
   Empty dates stay unresolved. `review_reference` is a safe operator-controlled
   identifier, not a path. Missing indexed mappings stay unknown. Without a frame
   index, only the rows of this CSV enumerate the subset.
2. Explicitly adopt reviewed dates from a generic CSV with
   `sample_id,file,date,hour,weekday,capture_slot`. Only `sample_id,file` are required;
   optional columns may be omitted or empty. The importer ignores weekday labels,
   preserves optional hour and writes a new operational mapping. Existing capture-slot labels are mapped to opaque safe group digests. It does not
   establish that evaluation labels are automatically production-verified.

For option 2 (choose the actual format yourself; no date guessing):

```fish
read -l -P 'Date format (%Y-%m-%d, %d/%m/%Y, %m/%d/%Y or %d.%m.%Y): ' date_format
read -l -P 'Safe review reference for your explicit date adoption: ' date_review
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli import-dates \
  --input "$date_input" --output ground_truth/observation-dates.csv \
  --date-format "$date_format" --timezone "$camera_zone" \
  --review-reference "$date_review" --accept-reviewed-dates
set -l observation_dates "$PWD/ground_truth/observation-dates.csv"
micro "$observation_dates"
```

For option 1 instead, run `set -l observation_dates "$date_input"` in this terminal.
Imports refuse to overwrite an existing mapping; choose a fresh output if needed.
Retain an untouched evaluation set separately; do not adopt held-out evaluation
labels into a dataset used to tune or claim detector accuracy.

Hours are optional integers 0–23. A reliable local `14:33:21` capture may supply an
hour bucket 14, while `exact_timestamp=2030-01-04T14:33:21+01:00` retains all supplied
precision (example is synthetic). Offset/civil values must match the camera zone.
Date-only observations need no hour. DST repeated/nonexistent hour labels remain
explicit and do not invalidate a separately reviewed day. Do not invent midnight.

`capture_group` optionally identifies one independently established capture event.
Repeat decoded frames from that capture must share a group. Safe IDs are lowercase
letters/digits/underscore/hyphen, at most 64 characters, excluding reserved device
names. Same encoded bytes count once regardless of file/group/date. Re-encoded
copies need appropriate reviewed grouping; no perceptual deduplication is performed.
`source_order` is optional nonnegative explicitly established **camera chronological**
order within this source; never copy frame ordinals merely because they increase.

## Configure and run a small crane analysis

In `crane.local.toml`, set normalized `[x1,y1,x2,y2]` around the expected fixed mast,
excluding sky/vegetation/player overlays where possible. Use original dimensions;
do not crop or replace masters. Configure red hue ranges (OpenCV 0–179), saturation/
brightness bounds, number/support of horizontal height bands, red-density thresholds,
median-brightness range and contrast. The example parameters are provisional, not
universal thresholds. Test a small diverse development subset before wider analysis.

A low red signal stays UNKNOWN unless both configured visibility checks pass and
the specific image has an operator-reviewed `visibility_reviewed=true` flag. Add
that only after visually checking that an absent mast would have been observable;
never set it automatically from brightness. Bright storm/occlusion scenes can still
be unreliable. UNKNOWN never becomes ABSENT through temporal smoothing.

```fish
read -l -P 'Safe project ID: ' project_id
read -l -P 'Safe camera ID: ' camera_id
read -l -P 'Safe source registration/reference ID: ' source_id
read -l -P 'Safe archive binding ID: ' archive_id
read -l -P 'New analysis run ID: ' run_id
set -l index_args
if test -n "$frame_index"
    set index_args --frame-index "$frame_index"
end
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli analyze \
  --archive-root "$archive_root" $index_args --date-index "$observation_dates" \
  --config configs/events/crane.local.toml --results results/construction-events \
  --project-id "$project_id" --camera-id "$camera_id" --source-id "$source_id" \
  --archive-id "$archive_id" --timezone "$camera_zone" --run-id "$run_id" \
  --mode daily --minimum-support 2
```

Default daily mode selects the first indexed observation per dated day. Weekly
mode provides a coarser first pass; both can miss short/intra-day events. `--mode all`
analyzes the subset completely. Unknown dates remain eligible unless filtered.
For a known event interval, use a **new run ID**, `--mode all --start YYYY-MM-DD
--end YYYY-MM-DD`, with the actual reviewed boundaries supplied by you. All other
arguments stay the same. Add `--expected-start/--expected-end` only when an expected
observation window is independently known; otherwise no date is labeled missing.
An optional `--source-fingerprint` accepts a known source SHA without inventing one.

Counts describe work, not accuracy: requested/processed/executed/cached/skipped,
classified reasons, total pre-publication elapsed time and mean detector seconds.
Ctrl+C requests cooperative cancellation between images; synchronous native calls
are not forcibly interrupted. Partial/cancelled runs preserve explicit accounting.
Exit 0 = completed, 1 = partial/cancelled, 2 = classified operation/configuration failure.
Malformed/incomplete stores fail explicitly; do not edit digested JSON to repair them.
Preserve failed output for operator review; use a new run instead of overwriting it.

## Connect results to the local application

```fish
micro configs/events/operator.local.toml
```

Set `synthetic=false` deliberately for private local results; keep explicit
`acknowledge_local_private_data=true`. Set `results_root` to the authorized results
directory. Set the archive entry's project/camera/source/archive IDs and timezone
to the **same values used for analysis**, and `root` to the authorized image root.
Paths may be absolute or relative to this local TOML file, not to the shell cwd.
The copied template is synthetic until you change it. Do not commit this file.
Use a dedicated results directory; do not point at unrelated company directories.

```fish
env PYTHONPATH="$PWD/src" BAUFORTSCHRITT_LOCAL_CONFIG="$PWD/configs/events/operator.local.toml" \
  .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

Start `npm run dev` from `frontend/` in another terminal. Open the same loopback URL,
select the configured scope, open **Bautagebuch**/**Terminplan**, select the run and
date/status/type filters. Local private operation has a distinct notice. Evidence
access is ID-based, scoped and rehashed. Never use `--host 0.0.0.0`, expose a reverse
proxy/tunnel, or publish this unauthenticated application to a network.

## Record, verify and reuse

In Bautagebuch, **Manuelle Beobachtung erfassen** records a selected event type,
description, optional day, reviewer reference and reason. Only the crane-mast event
is automatic; other categories are explicit human records. An optional selected
evidence image is linked. **Ereignis prüfen** records verification/correction/rejection
with an explicit day for approval/correction. Reviewer references are audit labels,
not authenticated identities. Original auto interval and all prior decisions remain.
The daily chart shows a milestone only for a supplied confirmed day; it never turns
an appearance interval into a duration bar. Manual activity bounds are CLI/API only.

Equivalent CLI example for a synthetic manual record (use the current revision):

```fish
set -l manual_revision (env PYTHONPATH="$PWD/src" .venv/bin/python -c \
  'from pathlib import Path; from baufortschritt.events.storage import ResultStore; print(ResultStore(Path(".build-tmp/crane-demo/results")).load("synthetic-demo")["revision"])')
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli manual \
  --results .build-tmp/crane-demo/results --run-id synthetic-demo --expected-revision "$manual_revision" \
  --reviewer synthetic-operator --reason 'Synthetic independent inspection' \
  --event-type WALLS_VISIBLE --description 'Synthetic manual wall observation' --day 2030-01-05
```

For an existing event, get its current IDs/revision locally:

```fish
env PYTHONPATH="$PWD/src" .venv/bin/python -c \
  'from pathlib import Path; from baufortschritt.events.storage import ResultStore; r=ResultStore(Path(".build-tmp/crane-demo/results")).load("synthetic-demo"); print("revision",r["revision"]); print("event",r["events"][0]["event_id"])'
read -l -P 'Current event ID: ' event_id
read -l -P 'Current revision integer: ' revision
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli review \
  --results .build-tmp/crane-demo/results --run-id synthetic-demo --expected-revision "$revision" \
  --event-id "$event_id" --reviewer synthetic-operator --reason 'Synthetic visual date review' \
  --action verify --day 2030-01-04
```

Use `--action correct --day ...` for explicit correction or `--action reject` without
`--day` for rejection. Refresh the application after separate CLI reviews. Concurrent
stale revisions are rejected; reload before resubmitting. A crashed writer can leave
a lock requiring operator investigation, never automatic destructive cleanup.

Restarting backend/frontend or reopening a run only reads results. To measure cache
reuse, rerun `analyze` with identical inputs/configuration and a **different run ID**:
features are reused, image integrity is still checked. To rerun the synthetic analysis:

```fish
env PYTHONPATH="$PWD/src" .venv/bin/python -m baufortschritt.events.cli analyze \
  --archive-root .build-tmp/crane-demo/archive --frame-index .build-tmp/crane-demo/archive/frame_index.csv \
  --date-index .build-tmp/crane-demo/reviewed-dates.csv --config .build-tmp/crane-demo/detector.toml \
  --results .build-tmp/crane-demo/results --run-id synthetic-reuse \
  --project-id synthetic-project-a --camera-id synthetic-camera-a-1 --source-id synthetic-source \
  --archive-id synthetic-archive --timezone Europe/Berlin --mode all --synthetic
```

The synthetic flag identifies fixture inputs; never use it for company data. The
demo UI run remains available and its reviews are not replaced. No real-world
accuracy follows from cache counts or synthetic results. Independent useful-event
evaluation remains required.
