# ADR-006: Configuration-driven camera profiles

Status: Accepted (explicit configuration constraint). Date: 2026-12-04.

## Context

Timestamp overlays, date formats, cadence and zones differ between cameras. Existing
research has fixed crop coordinates and pilot assumptions that must not become
production constants.

## Decision

Use versioned, explicit camera profiles with project/camera identity, timestamp
regions/formats, capture cadence, zone and default reference hour. Start with TOML
and a strict version-1 loader. Commit only
synthetic examples; exclude `*.local.toml` profiles. No automatic environment/path
discovery or implicit timestamp defaults. Snapshot/hash effective profiles per run
when the dataset pipeline is implemented.

## Consequences

Unknown/missing keys, unsupported schema versions, unsafe identifier syntax and
invalid numeric ranges fail early. Foundation v1 has date/hour rectangles; weekday,
operating windows and profile migration require an explicit schema evolution.

## Foundation review amendment

The first task explicitly deferred semantic checks. The review found that accepting
unknown zones/arbitrary formats and bypassing validation through direct value
construction would weaken the next ingestion boundary. Before release, v1 now
validates both construction paths, Windows-reserved IDs and a portable numeric
date/hour format grammar. Pinned `tzdata` is a justified engine runtime dependency:
it provides the same IANA lookup on Windows/Linux without host database discovery.
Numeric ROI bounds can be checked against supplied dimensions without decoding.
Profiles are limited to 64 KiB. No real timestamp parsing, DST resolution, OCR or
media processing is implemented. No accepted dependency direction is changed.

Alternatives: hardcoded per-camera production scripts, unversioned permissive config,
global settings shared across projects (risk misconfiguration and silent fallbacks).
Traceability: FR-PRJ-003/004/005; tests in `tests/unit/test_config.py` and
`tests/integration/test_foundation.py` cover only the stated foundation scope.

## Recognition implementation note

Explicit schema 2 now adds ordered OCR settings and optional weekday regions while
preserving schema-1 loading and canonical hashes. This evolves the accepted versioned
configuration decision; it does not make pilot geometry a production default or
replace timestamp evidence/validation policy. See [camera profiles](../architecture/camera-profiles.md)
and proposed ADR-009. The preceding foundation-only implementation statements are
historical scope, not claims that recognition remains unimplemented today.
