# ADR-001: Modular monorepo

Status: Accepted (explicit project constraint). Date: 2026-12-04.

## Context

The product must grow from reusable dataset processing into a multi-project,
multi-camera employee application. Research scripts cannot provide the application's
dependency boundaries or lifecycle. Separate services would add operational cost
before independent scaling requirements are established.

## Decision

Keep frontend, backend, processing engine, configuration, tests and documentation
in one repository, with explicit module boundaries. Use a modular monolith and
add directories when implementation needs them. Preserve experiments separately.

## Consequences

Cross-layer changes can be reviewed together. Tests and documentation share stable
requirement IDs. Imports must enforce the layer boundaries; directory separation
alone is insufficient. No premature microservices, Kubernetes, Redis or Celery.

Alternatives considered: a single research-script application (poor maintainability),
polyrepo/microservices (unnecessary coordination and deployment overhead now).
Traceability: FR-PRJ-001/002, NFR-MNT-001, NFR-EXT-001; see
[system architecture](../architecture/system.md).
