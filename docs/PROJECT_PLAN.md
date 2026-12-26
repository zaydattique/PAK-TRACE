# Project Plan

**Prepared for:** Dua Fatima  
**Course:** Advance Database Management  
**Course reference:** CS-3102-CS-261-BS-CS-5C  
**Institution:** DHA Suffa University

## Objective

Deliver a complete, presentation-ready inter-city investigation system that demonstrates distributed database concepts through real PostgreSQL operations and usable investigation workflows. The application must work from desktop and mobile browsers and support concurrent devices subject to actual host capacity.

## Scope

- Secure sign-in and role-based access for administrators, investigators and read-only reviewers.
- Case creation, city ownership, status changes, notes, assignments and cross-city references.
- People associated with cases in roles such as suspect, witness and victim.
- Evidence registration, metadata, custody transfers and append-only custody history.
- Investigation timelines and audit history.
- Live city-node health and database connectivity.
- Local and cross-city search with source-node attribution.
- A distributed database laboratory demonstrating fragmentation, replication, FDW, concurrency, network isolation and prepared-transaction recovery.
- Fictional seed data and a guided presentation scenario.

Out of scope: operational policing, real personal/criminal data, public self-registration, facial recognition, automated guilt scoring, external law-enforcement integrations and claims of legal evidentiary validity.

## Delivery phases

### Phase 1: Project specification and agent handover

Deliver a complete repository-level specification so a new developer can continue without needing the original conversation or separate project files.

- Establish AGENTS.md with non-negotiable implementation, security, testing and VPS safety rules.
- Document the current architecture and trust boundaries.
- Document node topology, data ownership, fragmentation, replication, FDW, concurrency and prepared-transaction design.
- Document the current API inventory and known limitations.
- Document repository structure and responsibility of each important file.
- Document the VPS facts already observed, deployment constraints, operational expectations and commands that must not be treated as implemented until verified.
- Document project history, current commit/PR baseline, known technical debt and verification status.
- Define the remaining delivery phases, acceptance criteria, privacy policy and academic presentation requirements.
- Reconcile all documentation with the code that actually exists. Planned features must be labelled as planned.

**Phase 1 exit condition:** a fresh agent can clone the repository, read README.md and AGENTS.md, follow the documentation index, identify the exact implementation gaps and continue on PR #1 without relying on prior chat context. No live deployment or unverified database feature is claimed as complete.

### Phase 2: Application and distributed database implementation

- Replace bootstrap-only schema management with versioned migrations and least-privilege database roles.
- Complete authentication, role enforcement, account consistency and secure session handling.
- Complete case, person, evidence, custody, assignment, notes, audit and search workflows.
- Complete top-level People and Evidence screens and remove dead-end placeholder navigation.
- Implement horizontal fragmentation, derived fragmentation and database-backed completeness, disjointness and reconstruction checks.
- Configure postgres_fdw and bounded global queries with source-node attribution and explicit partial/unavailable results.
- Define and configure the final logical replication topology, monitoring, lag reporting and recovery.
- Implement genuine MVCC/row-lock demonstrations and a durable two-phase commit coordinator/recovery workflow.
- Handle node outages, local autonomy, reconnect and reconciliation safely.
- Add backend, database, API contract, frontend and browser tests; pin dependencies and commit lockfiles.
- Refactor existing code into clear modules without duplicating behaviour.

**Phase 2 exit condition:** core workflows and distributed database demonstrations are implemented, automated tests pass, and all displayed system state comes from real database checks.

**Status: COMPLETE.** Verified on commit 73c319182f084fce4eb55217feb8c3a70e1afc80. GitHub Actions run 301 passed: 39 backend tests against three independent PostgreSQL 16 clusters, including FDW, logical replication, node outage/reconnection, MVCC, assignments, monitoring-role restrictions and prepared-transaction recovery; frontend TypeScript check and production build passed. Manual physical-device/browser review and VPS deployment remain Phase 3 work.

### Phase 3: Release, VPS deployment and academic presentation

- Re-fetch main, review the complete PR diff and resolve integration issues.
- Run clean-clone installation, migrations, backend tests, frontend typecheck/build and database integration tests.
- Review secrets, permissions, SQL safety, audit integrity and network exposure.
- Deploy the exact verified commit to a dedicated PAK-TRACE path/service and HTTPS virtual host on the shared VPS.
- Preserve all unrelated websites and services; verify them before and after deployment.
- Test from multiple independent devices and record the tested commit SHA.
- Prepare the report, slides, viva guide, screenshot guide and reproducible demonstration using verified implementation evidence only.

**Phase 3 exit condition:** a clean deployment is repeatable and recoverable, all release checks are recorded, multiple devices complete core workflows and academic deliverables match the tested build.

## Acceptance criteria

1. Each city node has its own database instance and independent data ownership.
2. Fragmentation predicates are collectively exhaustive and mutually exclusive for valid records.
3. Derived records remain with their parent case and cannot be orphaned or written to the wrong city.
4. Logical replication is configured, monitored and verified by comparing actual publisher/subscriber state.
5. FDW queries retrieve remote records and identify their source node.
6. During a controlled partition, permitted local operations continue while remote-dependent operations report partial/unavailable state accurately.
7. Reconnection and recovery do not silently discard or duplicate records.
8. Concurrent updates demonstrate PostgreSQL MVCC and row-lock behaviour with tested conflict handling.
9. Two-phase commit uses PostgreSQL prepared transactions and has a tested in-doubt recovery path.
10. Authentication, authorization, validation and audit logging are enforced by the backend.
11. Desktop and mobile layouts support the same core workflows.
12. Multiple independent devices can use the system concurrently within measured host capacity.
13. Tests and documentation distinguish passed, failed and not-yet-run checks.
14. VPS deployment does not change unrelated services or expose PostgreSQL ports publicly.
15. All demonstration data is fictional and all academic claims are supported by captured evidence.

## Project ownership

Dua Fatima is the student project owner. The repository is the source of truth for requirements, implementation and evidence. Any change to scope, schema or deployment must be reflected in documentation and tests.