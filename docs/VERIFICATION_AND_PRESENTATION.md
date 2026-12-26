# Verification and Presentation

## Verification policy

A feature is complete only when its behaviour is implemented and verified. The UI must not manufacture success states. Each verification run records date, commit SHA, command or test name, outcome and relevant evidence.

## Automated test layers

### Backend

- authentication and role authorization
- request validation and error handling
- case lifecycle and assignment rules
- person-to-case relationships
- evidence registration and custody history
- audit event creation and access controls
- pagination and cross-city search
- health endpoint accuracy

### Database

- migrations apply to all three independent clusters
- horizontal fragmentation completeness and disjointness
- global reconstruction matches source fragments
- derived-fragment parent integrity
- logical replication data convergence
- FDW reads and source-node attribution
- remote-node-unavailable behaviour
- MVCC snapshot behaviour and row-lock contention
- prepared transaction commit, rollback and in-doubt recovery

### Frontend and browser

- login, logout and session expiry
- dashboard navigation and role-specific access
- create, read, update and search cases
- person and evidence workflows
- custody transfer and audit timeline
- responsive desktop, tablet and mobile layouts
- network errors and unavailable-node states
- keyboard and form accessibility

## Distributed database demonstrations

The presentation must use real SQL sessions and real node state. Each demonstration should capture the command, result and explanation.

1. **Fragmentation:** insert records for each city and show that each authoritative row exists on its designated node.
2. **Reconstruction:** run the global union query and compare it with the combined local fragments.
3. **Derived fragmentation:** create dependent case records and verify they remain on the parent case's node.
4. **Logical replication:** insert on the publisher and verify the subscriber receives the row; show subscription state and lag.
5. **FDW:** query remote records from another node and show source-node attribution.
6. **Partition/local autonomy:** make one remote participant unavailable in a controlled test; show permitted local work continues while remote-dependent work reports partial/unavailable state.
7. **Recovery:** restore connectivity and verify the documented reconciliation path.
8. **MVCC and locking:** use two independent sessions to demonstrate snapshots and row-level lock waiting/conflict.
9. **Two-phase commit:** prepare a transaction on each participant, inspect pg_prepared_xacts, then commit or roll back using the recovery workflow.
10. **Multi-device usage:** sign in from multiple browsers/devices and perform separate supported actions concurrently.

Never run a destructive partition or recovery demonstration against unrelated production databases. Use only the dedicated PAK-TRACE clusters and seeded test records.

## Required academic deliverables

- A 16 to 18 page project report describing architecture, distributed database design, implementation, testing, screenshots, limitations and conclusion.
- An 8 to 10 slide presentation with a concise problem statement, architecture, database concepts, application walkthrough, test evidence and conclusion.
- A viva guide containing at least 35 questions and answers covering fragmentation, replication, FDW, distributed transactions, MVCC, locking, failure handling, security and implementation decisions.
- A screenshot guide identifying each screen and database result to capture.
- A reproducible test record and deployment instructions.

All deliverables must be generated from the actual final implementation. Any screenshot or claim must identify the tested build and must not be fabricated.

## Presentation sequence

1. Introduce the project and its academic objective.
2. Sign in and show the investigation dashboard.
3. Create or open a fictional case and show its city ownership.
4. Add a person, evidence item and custody event.
5. Show local and global case search.
6. Demonstrate fragmentation and reconstruction.
7. Show replication and FDW.
8. Demonstrate concurrency and prepared-transaction recovery.
9. Show multi-device use and close with verified results and limitations.

## Final release checklist

- [ ] Fresh clone and documented installation succeed.
- [ ] All migrations apply cleanly to all three nodes.
- [ ] All backend, frontend, database and browser tests pass.
- [ ] No secrets or real personal data are present in Git history or release artifacts.
- [ ] Node, replication and transaction indicators reflect actual database checks.
- [ ] Nginx configuration validates and HTTPS works.
- [ ] Existing production websites remain healthy.
- [ ] At least two independent devices complete core workflows.
- [ ] Report, slides, viva guide and screenshot guide match the tested build.
- [ ] Repository commit SHA and test evidence are recorded for the presentation.