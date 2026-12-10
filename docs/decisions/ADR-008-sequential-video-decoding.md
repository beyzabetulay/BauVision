# ADR-008: Sequential decoding through PyAV

Status: **Proposed** — implemented development choice; company review of native
provisioning, supported platforms, resource isolation and licensing remains open.
Date: 2026-12-04.
Traceability: FR-VID-001–005, FR-ING-001/003/008/011, NFR-MNT/TST/PER/FILE/EXT.

## Decision and evidence

Use the optional `video` extra, pinned to PyAV 16.0.1, behind a small SequentialDecoder
protocol. A decoded AVFrame supplies pixels, PTS and time base together. Demux/decode
the selected stream sequentially, including delayed frames at EOF. Use one CPU decoder
thread, no frame-rate filter, seek/sampling or image/metadata stream zipping.

Native synthetic MP4/H.264 (with reordered packets), WebM/VP9, rational VFR timing,
duplicate visual frames, multi-stream choice and display rotation are verified.
PyAV's linked FFmpeg library versions are recorded separately from CLI ffprobe.
No throughput, arbitrary-media safety or Windows compatibility claim follows.

PyAV was absent; the user explicitly approved a scoped binary-wheel download and
installation into the repository's existing `.venv`. No NumPy dependency is needed:
the adapter packs RGB24 rows directly from the same frame's native plane. Base engine
imports/inventory work without PyAV; requesting decoding without it yields a classified
error. Native packages/browsers/system libraries are never installed automatically.

## Alternatives

| Approach | Assessment |
| --- | --- |
| Installed FFmpeg CLI | Strong sequential decoder, but rawvideo alone has no per-frame PTS. Separately pairing ffprobe/showinfo with images needs an additional bounded, verified correspondence protocol; do not zip independent streams. A future adapter could use a self-describing transport with verified timestamps/pixels. |
| Installed OpenCV | Useful image/CV tooling, but CAP_PROP_POS_MSEC/FRAME_COUNT/FPS do not provide the required exact rational per-frame provenance contract. It was not selected or claimed reliable for VFR. |
| PyAV | Direct AVFrame correspondence, rational timestamps, CPU operation and explicit native lifecycle; requires a reviewed optional binary dependency and native deployment testing. Selected. |

## Consequences

Native decoding remains in-process. Limits bound Python input reads, packets accepted
for decoding, RGB payloads, synchronous buffering and cooperative elapsed-time checks;
the 300-second default budgets decoder opening/iteration only. Expensive synchronous
consumers have no implicit overall timeout; callers may explicitly set an overall
deadline. Decoder/consumer/overall durations are reported separately.
they do not impose a hard native RAM quota or interrupt a stuck C call. A future
approved worker/process isolation boundary is required before untrusted production
media. No job broker is introduced.

Strict decode flags, corrupt packet/frame checks, declared-count reconciliation and
source revalidation detect observed failures. EOF without a declared count produces
an explicit unverified-coverage warning; no decoder can prove every original camera
capture was present. PTS remains a media timeline, never a camera capture timestamp.

See the [video ingestion specification](../architecture/video-ingestion.md) for
ownership, partial results, cancellation, diagnostics and filesystem limitations.
