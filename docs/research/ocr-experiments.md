# OCR research summary

## Evidence source and scope

This summary combines the project's supplied pilot observations with a static review
of the four existing experiment scripts. No original company images, videos, pilot
ground-truth files or pilot outputs were opened, copied or processed. No original
pilot benchmark was rerun. Numeric
pilot outcomes below are supplied observations, not independently reproduced results.

The scripts remain separate from production code, unchanged and untracked in this
session. Ordinary string literals and comments were redacted from source-review
output; code structure and f-string templates were reviewed. A local
source-literal scan found no absolute home/mount/Windows paths, HTTP URLs or common
credential markers in those scripts. This limited scan does not certify absence
of private labels or sensitive relative names; fixed pilot labels are a reason not
to stage the scripts automatically.

## Existing experiments

| Script | Purpose observed in source | Limitations |
| --- | --- | --- |
| `experiments/02_image_quality/ocr_benchmark.py` | Crop the overlay and compare grayscale/scale/CLAHE/adaptive-threshold/blackhat variants using a local Tesseract subprocess | Fixed ROI, command-line input directory, unreadable-image skips, no production provenance, missing subprocess exit/timeout handling |
| `experiments/02_image_quality/ocr_split_benchmark.py` | Separate date/hour/weekday regions and compare preprocessing with character whitelists | Fixed regions and sample-image diagnostic writes; no independent timestamp-validation or review lifecycle |
| `experiments/02_image_quality/ocr_hour_benchmark.py` | Narrow hour crop, compare PSM 7/8/13, validate numeric range, score against fixed pilot labels | Hardcoded labels and denominator 19; filename-derived index assumes a particular pilot. Repeated samples reduce independence. Range validity is not timestamp correctness. |
| `experiments/02_image_quality/create_validation_sheet.py` | Generate a contact sheet and an initially empty validation table | Writes beside inputs, fixed image/ROI assumptions, does not independently label or validate observations |

These are research scripts with top-level execution, not import-safe engine modules.
Do not run them automatically during package imports or test collection. A future
adapter must check errors, tool versions, deadlines, dimensions and source accounting
instead of porting silent skips or hardcoded pilot indexing.

## Supplied preliminary observations

- Overlay regions can be separated into date, hour and weekday.
- Full timestamp/full time including seconds was unreliable under changing illumination;
  date recognition benefited from alternative preprocessing. Syntactically valid wrong
  candidates occurred, so syntax alone cannot terminate evidence/validation work.
- Hour recognition is sufficient for the initial hourly selection goal **when the
  capture date is independently validated**. Hour OCR alone cannot supply a date.
- Adaptive Gaussian Thresholding with Tesseract PSM 8 and PSM 13 reportedly achieved
  19/19 correct hour recognitions in the small pilot.
- The pilot includes repeated frames and only 12 unique capture hours. These are
  from one day, not 19 independent observations; the result is not production accuracy.
- PSM 8 and 13 use the same Tesseract engine. Their agreement is correlated evidence,
  not independent verification.
- Validation across independent dates, lighting, cameras and failure conditions
  remains required. Weekday recognition is not required for the initial hourly
  dataset, but can later supply consistency evidence rather than a guessed date.

## Validation plan before production OCR acceptance

1. Define independent sampling groups by date, source/camera and capture event.
   Keep duplicate frames within one group so training/tuning and validation do not
   share the same underlying capture.
2. Obtain separately authorized, independently labeled validation material under
   company controls; this foundation uses synthetic fixtures only. Do not access
   company material as part of this task.
3. Cover bright/dark lighting, overlay shifts, blur/compression, occlusion, invalid
   dates/hours, repeated/missing captures, timezone boundaries and DST ambiguity.
4. Record method/PSM/tool/language-data/profile versions, label provenance and
   per-group results. Report date/hour accuracy, false automatic acceptance,
   unreadable/review rates and missing/duplicate outcomes separately.
5. Approve an evidence/acceptance policy before automatic promotion. Do not tune
   against the held-out validation set or present recoverable candidates as correct
   final timestamps. Every unresolved case stays in review.

The new configured engine separately executes synthetic OCR tests and local evidence
evaluation; no pilot annotations were copied into fixtures. One dark synthetic case
produced the same wrong valid hour (22 instead of 12) with PSM 8/13; a configured
grayscale/PSM-7 diagnostic recovered 12 and exposed disagreement. This illustrates
failure handling, not independent company reliability. See the
[recognition specification](../architecture/timestamp-recognition.md) and
[user-operated validation](../user-guide/ocr-validation.md). Multi-month/nighttime
company validation remains incomplete. Traceability:
FR-ING-004/005/009/010, FR-DAT-003, ADR-006/007.


## Current priority

This historical OCR evidence remains supporting documentation. The current product
priority is [construction information](construction-information.md), using available
reviewed day-only/optional-hour mappings without another OCR calibration campaign.
The unchanged legacy originals now have exact local exclusions as documented in
[legacy artifacts](legacy-artifacts.md); none of their pilot labels is published.
