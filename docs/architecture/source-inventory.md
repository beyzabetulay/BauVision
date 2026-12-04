# Source inventory specification

Implemented on `feat/source-inventory`, based on updated main/foundation `d27f11f`.
Scope: local registration, streaming fingerprints and header metadata. No source
copying, extraction/decoding, OCR, capture timestamps, dataset generation, persistent
database or new frontend/backend endpoint is implemented.
This describes the inventory module's scope. Separately implemented sequential
decoding is specified in [video-ingestion.md](video-ingestion.md).

## Modules and dependency direction

| Module | Responsibility |
| --- | --- |
| `core/identifiers.py` | One portable validator and ProjectId/CameraId/SourceId string value types; configuration reuses it without changing its errors/invariants |
| `ingestion/models.py` | Frozen content/file/profile/provenance/metadata/registration values |
| `ingestion/errors.py` | Classified path/inspection/registration errors with sanitized messages |
| `ingestion/fingerprint.py` | Authorized root resolution, regular-file checks, descriptor snapshots and bounded SHA-256 |
| `ingestion/ffprobe.py` | Configurable local argument-array adapter and structured JSON normalization |
| `ingestion/inventory.py` | Small VideoInspector protocol, source-type inference and in-memory registration transaction |

The engine imports no application, database, OCR or image-processing libraries.
It adds no Python dependencies. `SourceInventory` can be used by future CLI commands,
application services and jobs. Callers must authorize project membership and local
source roots before invoking it; IDs and directory containment are not authentication.

## Identity, association and provenance

- **ContentFingerprint:** SHA-256 of all file bytes plus actual byte count. Equal
  fingerprints identify duplicate-content candidates, not one unique registration,
  similar images, capture events or proof of mathematical collision impossibility.
- **SourceId:** registration identity, generated as `src_` plus UUID4 hex by default,
  or explicitly supplied. Unique within an inventory instance; independent project,
  camera, profile revision and file-location associations remain distinguishable.
- **ProjectId/CameraId/SourceId:** shared lowercase ASCII syntax
  `[a-z0-9][a-z0-9_-]{0,63}`, excluding Windows device names. Direct construction
  validates values. Project/camera values must match the validated CameraProfile.
- **FileIdentity:** device/inode/size/mtime-ns/ctime-ns observations, not the content
  hash. Access time is excluded because reads may change it through the OS.
- **AuthorizedLocalSource:** explicit pathlib root/path; private fields are omitted
  from repr and never included in SourceRegistration. Runtime callers may authorize
  external roots; this development task only uses repository-local synthetic files.
- **CameraProfileReference:** project/camera, schema version and SHA-256 over UTF-8
  canonical effective settings (`asdict`, sorted JSON keys, compact separators,
  ASCII escapes). Whitespace changes in TOML do not change this logical reference.
  No duplicate camera configuration model is introduced. Persistent profile snapshots
  are a future caller/storage responsibility.
- **SourceProvenance:** actual UTC registration audit time and engine package version.
  It is never a capture timestamp. Deployment commit/build identity remains caller-owned;
  the engine does not inspect Git or discover company files.

Registration records contain no source filenames or absolute paths. Internal stat
observations and hashes are still sensitive metadata in a future real application;
backend services must design scoped export schemas instead of dumping internal values.

## Workflow and duplicate policy

1. Validate identifiers and exact project/camera/profile association before source I/O.
2. Resolve a caller-authorized regular local file, rejecting root/symlink escapes.
3. Infer Video from supported suffixes or ImageArchive from archive suffixes; an
   explicit SourceType is required for unknown extensions. Suffixes are routing hints,
   not proof of valid media. An explicit type must be the enum, not an arbitrary string.
4. Hash in bounded chunks and observe descriptor/path identity.
5. Inspect video header metadata through the injected VideoInspector; archives are
   hash-only, with `metadata=None`. No archive validation, recursion or extraction.
6. Rehash and compare content plus file observations before publishing any record.
7. Under a small process-local lock, validate identity reuse/conflicts and publish an
   immutable registration/result. Hash/probe work occurs outside this lock.

The same unchanged canonical location, association, profile, content and metadata
automatically reuses the existing record/source ID/audit time. Explicit SourceId
reuse requires those same values; any mismatch raises `registration_conflict` and
never overwrites the original. A different location, camera or profile creates an
independent registration even for identical bytes. Changed content also creates a
new auto-generated registration; reuse of its former explicit ID conflicts.

Duplicate reference IDs are returned only within the requested project. Matching
content in another project still has the same fingerprint but produces an independent
registration without revealing the other project's source IDs. This is a safe
default, not a substitute for application authorization. RegistrationStatus is
`registered`, `reused` or `duplicate_content`; errors produce no partial record.
An archive's registered status means byte registration only, not a validated archive.

The inventory is in memory only. Different instances/processes do not share conflict
state; crash recovery, persistent indexing and distributed concurrency are future work.

## Video metadata contract

`FfprobeConfig` accepts a trusted executable name/path, positive finite timeout
(default 15 seconds) and response-byte validation limit (default 1 MiB).
The adapter records the available ffprobe version from the same structured response.
The tested local tools are FFmpeg/ffprobe 9.0.2; older native versions are not certified.
Missing tools are classified errors, never permission to install packages.

Arguments explicitly use JSON, selected metadata entries, `shell=False`, no stdin,
`-nofind_stream_info`, `-protocol_whitelist file` and a self-contained container
demuxer allowlist. There is no frame/packet output, `-count_frames`, `-show_frames`
or decoding heuristic. MOV external-track following remains disabled by ffprobe's
default. Playlists/concat/image-sequence/network demuxers are not allowed. The
trusted executable/its linked libraries still require company provisioning/isolation.
The child environment removes FFREPORT to prevent inherited native file-report
logging; command/stderr/source names are not emitted by this adapter.

Stream policy: reject missing/duplicate numeric stream identities; ignore cover-art
video streams (`attached_pic=1`); prefer a default video stream, then lowest numeric
index. Selection never depends on JSON order, resolution, codec or a particular FPS.
No real video stream produces `no_video_stream`.

| Field | Representation/semantics |
| --- | --- |
| Container/codec | Optional bounded tool labels, no filenames/tags retained |
| Selected stream index | Nonnegative integer, explicit selection policy |
| Width/height | Optional positive integers. Header-only ffprobe zero sentinels map to unknown, not valid zero resolution |
| Nominal/average rate | Separate positive Fraction values, preserving rational precision; differences are retained, not automatic proof of VFR |
| Stream/container duration | Separate nonnegative finite Decimal seconds. Effective duration prefers known stream duration, including genuine zero |
| File size | Optional declared nonnegative bytes; if present must match the streamed actual size |
| Declared frame count | Optional validated integer `nb_frames`; container-declared, never decoding-verified or estimated from duration × FPS |
| Inspector version | Optional bounded version label from `program_version.version` |

Missing/null/empty/`N/A` optional values become None; `0/0` rate means unknown.
Zero file size, duration and frame count remain known zero. Zero/negative known FPS,
negative sizes/counts, noninteger counts, nonfinite durations, duplicate JSON keys,
invalid structures and a zero frame count with positive stream duration fail
validation. No field is filled from camera cadence, current timestamp format, fixed
resolution, nominal FPS or neighboring files. Format duration may exceed video
duration because other streams exist; both facts are preserved.
Numeric rate tokens are limited to 128 characters and Decimal exponents to magnitude
128 before Fraction conversion, preventing small JSON exponents from allocating
enormous rational integers.

Disabling decoding has a measurable tradeoff: this ffprobe build reports unknown
MPEG-4 dimensions in a synthetic MP4 while still exposing rates/duration/count;
the WebM fixture exposes dimensions. Do not re-enable decoding to fill missing data.
ROI compatibility must be checked later against actual decoded-frame geometry.

## File mutation and resource behavior

SHA-256 uses 1 MiB reads by default (configurable 1 byte–16 MiB), without loading a
whole source. Descriptor/path snapshots and byte-count checks detect observable
replacement, truncation/growth or edits; hashing aborts if reads exceed initial size.
Registration repeats the bounded hash after probing, detecting persistent same-size
edits even on platforms with weak timestamps. Changed/unreadable files abort without
registration. Source bytes are opened read-only; OS access-time changes are possible.

This is not a filesystem snapshot or a lock against another writer. Adversarial
edit-and-restore races, hostile parent-directory replacement and later changes to
already registered locations require controlled/immutable runtime roots and future
job/storage isolation. Revalidate the recorded identity/hash before later decoding.
Do not treat a registration as permanent proof of current path contents.

Subprocess timeout bounds native execution. Response size is checked after capture;
it is not a hard stdout-memory or native-process RAM quota. Company deployment must
provide native resource/sandbox limits. No throughput/production security guarantee
is claimed. No mandatory external service or database is introduced.

## Classified errors and future integration

InventoryError exposes only ErrorCode: invalid association/source, outside root,
unreadable/changed source, unsupported routing type, missing/failed/timed-out ffprobe,
invalid metadata/no video, or registration conflict. Native stderr, command strings,
source paths and filenames are never included in general error messages. Injected
inspectors must return VideoMetadata or raise InventoryError; programmer errors are
not silently swallowed. Future API/UI messages require DE/EN/TR translations.

The separately reviewed `feat/video-ingestion` implements sequential decoding from
a fingerprint-matching registration, source/stream/frame ordinals and rational PTS/
time bases, partial accounting, cancellation and classified failures. It does not
infer capture timestamps, discard repeated frames or create permanent datasets.
