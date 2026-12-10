# ADR-002: Company-controlled deployment

Status: Proposed (hosting and operational approval pending). Date: 2026-12-04.

## Context

Construction media, schedules and BIM data are confidential. Company control and
no mandatory external processing/services are required constraints. No approved
host, identity provider, storage service or operating policy is supplied.

## Decision proposal

Deploy browser assets, FastAPI, processing workers, PostgreSQL and persistent media
volumes using Docker Compose on approved company infrastructure. Run FFmpeg and
Tesseract locally; self-host browser assets and OCR language data. Disable telemetry
and unnecessary outbound connections. Integrate approved identity and project policy
before real multi-user access.

## Consequences and open approval

IT must select hosting/OS, identity provider, TLS/secrets policy, filesystem/storage,
network policy, patching owners, quotas, backup/restore targets and retention.
Containerization alone supplies neither authorization nor data confidentiality.
No deployment artifacts or external services are introduced by this foundation.

Alternatives: public managed processing/cloud storage (outside authorized policy),
individual employee machines as the production service (insufficient shared control).
Traceability: NFR-DEP-001, NFR-SEC-001, NFR-AUTH-001/002, NFR-BCK-001,
NFR-EXT-002. Approval of this proposal remains a company IT decision.
