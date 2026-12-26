# Project Plan

**Prepared for:** Dua Fatima  
**Course:** Advance Database Management  
**Course reference:** CS-3102-CS-261-BS-CS-5C  
**Institution:** DHA Suffa University

## Objective

Deliver a complete, presentation-ready inter-city investigation system that demonstrates distributed database concepts through real PostgreSQL operations and usable investigation workflows. The system must be usable from desktop and mobile browsers and must allow several devices to use the application concurrently, subject to the capacity of the host.

## Scope

The application will support:

- Secure sign-in and role-based access for system administrators, investigators and read-only reviewers.
- Case creation, assignment, status changes, notes and cross-city case references.
- Persons associated with cases in clearly defined roles such as suspect, witness and victim.
- Evidence registration, metadata, custody transfers and an append-only custody history.
- Investigation activity timelines and audit history.
- City-node health and database connectivity based on live checks.
- Local and cross-city searches with source-node attribution.
- A distributed database laboratory that demonstrates fragmentation, replication, FDW queries, concurrency, network isolation and prepared-transaction recovery.
- Seeded fictional data and a guided presentation scenario.

Out of scope: real policing use, real personal/criminal data, public self-registration, facial recognition, automated guilt scoring, external law-enforcement integrations and claims of legal evidentiary validity.

## Delivery phases

### Phase 1: Specification and database foundation

- Complete the architecture, schema, data ownership and API contracts.
- Configure three independent PostgreSQL 16 city databases.
- Implement horizontal fragmentation and derived fragmentation with integrity constraints.
- Configure and verify logical replication for the selected replicated dataset.
- Configure postgres_fdw and global views/queries with clear source attribution.
- Establish authentication, audit events, migration strategy and fictional seed data.
- Add automated database tests for completeness, disjointness, reconstruction and replication correctness.

**Exit condition:** schema and migrations can be applied reproducibly; all three nodes are independently reachable; fragmentation invariants pass; replication and FDW queries return verified data.

### Phase 2: Application, distributed operations and presentation

- Implement the complete responsive React application and FastAPI API.
- Complete case, person, evidence, custody, assignment, timeline and audit workflows.
- Implement MVCC/row-lock concurrency demonstrations and genuine two-phase commit using PREPARE TRANSACTION, COMMIT PREPARED and ROLLBACK PREPARED.
- Implement node isolation, local autonomy, reconnection and recovery workflows with visible evidence of the actual database state.
- Add role/security tests, API tests, browser tests and multi-device verification.
- Deploy from this repository to the VPS without disrupting existing services.
- Produce the final report, slide deck, viva questions and screenshot guide from verified implementation evidence.

**Exit condition:** all critical user journeys and distributed database demonstrations pass; health indicators are sourced from real checks; a clean deployment and recovery procedure is documented and rehearsed.

## Acceptance criteria

1. Each city node has its own database instance and independent data ownership.
2. Fragmentation can be reconstructed and satisfies documented completeness and disjointness checks.
3. Derived fragments remain consistent with their parent records.
4. Logical replication is configured, monitored and verified by comparing actual source and subscriber data.
5. FDW queries retrieve records from remote nodes and identify their source.
6. During a controlled partition, a reachable city can perform permitted local operations; remote-dependent operations fail clearly and safely.
7. Reconnection procedures reconcile or report outstanding work without silently discarding records.
8. Concurrent updates demonstrate PostgreSQL MVCC and row-lock behaviour, including conflict handling.
9. Two-phase commit uses PostgreSQL prepared transactions and has a tested recovery path for in-doubt transactions.
10. Authentication, authorization, validation and audit logging are enforced by the backend.
11. Desktop and mobile layouts support the same core workflows.
12. A second and third device can use the system at the same time in a live presentation test.
13. Tests and documentation distinguish passed, failed and not-yet-run checks.
14. The production VPS deployment does not change unrelated website services or expose database ports publicly.

## Project ownership and decisions

Dua Fatima is the student project owner. The repository is the source of truth for requirements, implementation and evidence. Any change to scope, schema or deployment must be recorded in the relevant documentation and reflected in tests.