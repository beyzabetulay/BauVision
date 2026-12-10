# ADR-005: Separation of processing engine and application layers

Status: Accepted (explicit dependency constraint). Date: 2026-12-04.

## Context

Video/image processing must be reusable in tests and future jobs without a running
web server or database. Long-running operations need progress/cancellation.

## Decision

The engine lives in `src/baufortschritt` and exposes domain/configuration contracts.
It must not import FastAPI, React, SQLAlchemy, backend/frontend code or database
implementations. Backend services coordinate it; adapters own persistence/execution.
Future engine calls accept explicit progress and cooperative cancellation contracts
without an executor dependency. Native subprocesses require timeouts and controlled
termination through an adapter.

## Consequences

Offline engine tests do not require application services. API schemas/ORM models do
not become processing inputs by accident. The foundation checks imports/profile
loading with optional application/CV libraries blocked. Actual job protocol and
worker implementation are deferred; no Celery/Redis dependency is justified now.

Alternatives: processing inside route handlers (blocks requests and couples tests),
ORM-backed domain objects (couples processing to persistence).
Traceability: FR-ING-011, NFR-MNT-001, NFR-EXT-001, NFR-PER-002.
