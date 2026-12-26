# Phase 2 Implementation Status

**Status: Phase 2 complete**

**Branch:** implementation/core  
**Pull request:** #1 (open, draft, mergeable)  
**Verified commit:** ae53e34836b5479002eb12d631160517017562ae  
**CI run:** [Run #316](https://github.com/zaydattique/PAK-TRACE/actions/runs/51934895061)

## Delivered

### Application workflows
- City-bound JWT sessions and explicit handling when the account's home node is unavailable.
- Administrator account provisioning for investigator and read-only reviewer roles, including global email uniqueness checks and account activation/deactivation.
- Backend role enforcement and matching role-aware navigation/actions in the frontend.
- Case creation, status changes, local ownership, people records, evidence registration, notes, assignments and assignment completion/reopening.
- Append-only evidence custody registration and transfer events, with row locking and a case-level custody timeline.
- Append-only audit and custody history enforced by database privileges: the application login cannot UPDATE or DELETE those tables.
- Global People and Evidence directories, case search, audit history and explicit partial/unavailable states.
- Deterministic fictional demo data for all three city nodes.

### Distributed database
- Ordered checksum-verified migrations 001–007 and a separate migration/admin connection.
- Dedicated application logins without SUPERUSER, CREATEDB, CREATEROLE, REPLICATION or BYPASSRLS.
- Dedicated monitoring logins with pg_monitor membership and SELECT-only access to required application tables. Runtime API code does not use the bootstrap administrator credentials.
- Separate bootstrap and runtime environment templates. Bootstrap admin and replication credentials are not required by the systemd runtime environment.
- postgres_fdw foreign servers, user mappings for runtime and view-owner roles, foreign schemas, source-attributed global views and bounded per-source queries.
- One-way logical replication of reference_catalog from Lahore to Karachi and Islamabad. The dedicated replication login has REPLICATION and SELECT on that table only.
- Replication diagnostics inspect actual rows, publication, WAL senders, slots, subscription state and apply workers.
- A separate per-city case_registry is backfilled and maintained on case creation. Fragmentation verification compares registry IDs with case fragments, checks ownership/disjointness and validates people/evidence/notes/assignments/custody parent integrity.
- An isolated MVCC repeatable-read and NOWAIT row-lock demonstration using two PostgreSQL sessions.
- Two-phase commit journals are written to all participants before prepare. Commit/rollback decisions are recorded across participant journals. Recovery reads participant decisions, fails closed on conflicts or unknown decisions, and can continue from a surviving participant if the original coordinator is unavailable.
- Administrator Database Lab for FDW reads, replication checks, fragmentation verification, concurrency, prepared transactions and 2PC recovery.

### Reproducibility and automated verification
- Direct frontend/backend dependency versions are pinned; frontend/package-lock.json is committed.
- CI provisions three independent PostgreSQL 16 city clusters, provisions least-privilege application and monitoring logins, applies all migrations, configures FDW and logical replication, then runs integration tests and frontend typecheck/build.
- Backend result on verified commit ae53e34836b5479002eb12d631160517017562ae (Run #316): **39 passed** against the three independent clusters (one non-blocking Starlette/AnyIO deprecation warning).
- Frontend result: **TypeScript check and Vite production build passed**.
- Tests cover FDW source attribution, replication contents and worker/slot state, fragmentation registry detection, local operations during a city database outage, reconnection, 2PC commit and prepare-failure rollback, interrupted-prepare recovery, recovery after the original coordinator database becomes unavailable, MVCC/row locks, account provisioning, assignments, monitoring privileges and append-only audit/custody privileges.

## Verification boundaries

- Manual browser visual review and testing on physical mobile devices: not performed.
- Live VPS deployment, HTTPS, production PostgreSQL migration and regression checks against unrelated websites: not performed.
- Multiple independent presentation devices and measured VPS capacity: Phase 3.
- The case registry detects missing case rows while the owner-node registry entry survives. Total loss of the owner database still requires independent backup evidence.

No VPS services, PostgreSQL clusters, Nginx configuration or unrelated websites were changed during Phase 2.

## Exit decision

**Phase 2 exit condition is met on commit ae53e34836b5479002eb12d631160517017562ae (Run #316):** core workflows and distributed database demonstrations are implemented, the three-cluster automated test suite passes, and dashboard/database status is derived from actual database queries.

Keep PR #1 open and draft until Phase 3 release/deployment work is explicitly authorized. Do not merge or deploy as part of Phase 2.
