# Phase 2 Implementation Status

**Branch:** implementation/core  
**Pull request:** #1 (draft)  
**Status:** Implementation is substantially complete; verification is in progress. This is not a release sign-off.

## Implemented

### Application workflows
- City-bound JWT sessions and explicit handling when the account's home node is unavailable.
- Administrator account provisioning for investigator and read-only reviewer roles, including global email uniqueness checks and account activation/deactivation.
- Backend role enforcement and matching role-aware navigation/actions in the frontend.
- Case creation, status changes, local ownership, people records, evidence registration, notes, assignments and assignment completion/reopening.
- Append-only evidence custody registration and transfer events, with row locking and a case-level custody timeline.
- Global People and Evidence directories, case search, audit history and explicit partial/unavailable states.
- Deterministic fictional demo data for all three city nodes.

### Distributed database
- Ordered checksum-verified migrations 001–007 and a separate migration/admin connection.
- Dedicated application logins provisioned without SUPERUSER, CREATEDB, CREATEROLE, REPLICATION or BYPASSRLS.
- postgres_fdw foreign servers, user mappings for runtime and view-owner roles, foreign schemas, source-attributed global views and bounded per-source queries.
- One-way logical replication of the reference_catalog from Lahore to Karachi and Islamabad. The dedicated replication login has REPLICATION and SELECT on that table only.
- Replication diagnostics inspect actual rows, publication, WAL senders, slots, subscription state and apply workers.
- A separate per-city case_registry is backfilled and maintained on case creation. Fragmentation verification compares registry IDs with case fragments, checks ownership/disjointness and validates people/evidence/notes/assignments/custody parent integrity.
- An isolated MVCC repeatable-read and NOWAIT row-lock demonstration using two PostgreSQL sessions.
- Two-phase commit journals are written to all participants before prepare. Commit/rollback decisions are recorded across participant journals. Recovery reads participant decisions, fails closed on conflicts or unknown decisions, and can continue from a surviving participant if the original coordinator is unavailable.
- Administrator Database Lab for FDW reads, replication checks, fragmentation verification, concurrency, prepared transactions and 2PC recovery.

### Reproducibility and tests
- Direct frontend/backend dependency versions are pinned.
- frontend/package-lock.json has been generated and committed to this existing PR branch by CI.
- GitHub Actions now starts three independent PostgreSQL 16 clusters with logical replication and prepared transactions enabled, provisions roles, applies migrations, configures FDW/replication, runs backend tests, and performs frontend install/typecheck/build.
- Integration coverage includes FDW source attribution, replication contents, fragmentation registry detection, local operation during a database outage, reconnection, 2PC commit/prepare-failure rollback, participant-journal recovery, MVCC/row locks, account provisioning and case assignments.

## Verification status

| Check | Status |
|---|---|
| PR branch comparison with main | 0 commits behind at latest comparison |
| Frontend lockfile generation | Completed and committed |
| GitHub Actions backend integration job | Running; result not yet confirmed |
| GitHub Actions frontend typecheck/build | Running; result not yet confirmed |
| Manual browser/mobile workflow verification | NOT RUN |
| Live VPS migrations / FDW / logical replication | NOT RUN |
| VPS HTTPS deployment and unrelated-site regression | NOT RUN |

No VPS services, PostgreSQL clusters, Nginx configuration or unrelated websites have been changed by this repository work.

## Remaining before Phase 2 exit

1. Wait for the current GitHub Actions run, inspect both job results and fix any failures on this same branch.
2. Re-run the complete workflow on the final Phase 2 commit and record its successful run.
3. Perform a final code/security review of migration privileges, FDW credentials, replication recovery and prepared transactions.
4. Verify frontend workflows in desktop and mobile browsers. Automated build success alone does not prove visual or interaction quality.
5. Keep the limitation of the case registry explicit: it detects missing case rows while the owner-node registry entry survives, but cannot detect total loss of the entire owner database without independent backup evidence.

Do not mark Phase 2 complete until the clean three-cluster CI run passes and the final diff/docs are reconciled. Phase 3 remains separate and includes live VPS deployment, HTTPS, unrelated-site regression checks and presentation-device verification.
