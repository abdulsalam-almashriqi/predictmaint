# ADR 0001: Modular Monolith Architecture

- Status: Accepted
- Date: 2026-11-24

## Context

PredictMaint is an industrial predictive maintenance platform.
It must ingest sensor telemetry, store readings, detect abnormal
behavior, manage alarms, and later provide read-only AI-assisted
incident explanations.

The initial development is performed by one developer.
The system must remain testable and allow independent scaling
of its runtime components.

## Decision

Adopt a modular monolith architecture.

The project will use one codebase with clearly separated modules
and independently runnable processes.

The initial modules are:

- common
- simulator
- ingest_api
- storer
- detector
- agent

Runtime components communicate through an EventBus abstraction.

The initial EventBus implementations are:

- InMemoryBus for tests
- RedisStreamsBus for production

## Alternatives Considered

### Microservices from the beginning

Rejected because they introduce deployment and operational
complexity that is not justified for a single developer.

### One tightly coupled application

Rejected because it makes independent testing, maintenance,
and scaling of components harder.

## Consequences

- Modules must have clear responsibilities.
- Components communicate through defined interfaces.
- Runtime processes can be scaled independently.
- Tests can use InMemoryBus without requiring Redis.
- Redis Streams can be used in production without coupling
  business logic directly to Redis.

## Revisit When

Reconsider this decision when several independent teams own
different parts of the system.
