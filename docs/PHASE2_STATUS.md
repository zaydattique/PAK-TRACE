# Phase 2 Implementation Status

**Branch:** implementation/core  
**Pull request:** #1 (draft)  
**Status:** In progress. This document records code changes, not a release sign-off.

## Implemented on the branch

- Replaced the one-shot schema bootstrap with ordered SQL migrations and SHA-256 migration checksums.
- Added an explicit check that the seeded administrator account ID is consistent across all three city databases.
- Bound access tokens to the city node where the account was authenticated. Authentication no longer silently checks another node when the token's account node is unavailable.
- Restricted startup configuration to explicit CORS origins, a bounded access-token lifetime, a sufficiently long signing key and PostgreSQL connection URLs.
- Removed raw database exception messages from public node-health responses.
- Added global People and Evidence directory API routes with bounded per-node reads and explicit unavailable-node metadata.
- Added an opt-in deterministic fictional seed script for all three city databases.
- Replaced the People and Evidence explanatory screens with live directory views.
- Added append-only evidence custody registration and transfer events. Transfers lock the evidence row and record the previous and new handler.
- Added custody history to case detail and current handler to the evidence directory.
- Added a durable coordinator journal for two-phase commit. The coordinator decision is stored before participant finalization.
- Replaced unsupported bind placeholders in PREPARE/COMMIT/ROLLBACK PREPARED utility statements with a fixed command allowlist and safely quoted SQL literals.
- Recovery is coordinator-led and cannot override a durable decision. A transaction interrupted before a decision can only be recovered by rollback.
- Pinned direct frontend and backend dependency versions and added initial backend unit tests.

## Verification status

| Check | Status |
|---|---|
| Repository branch / PR comparison | Checked against main before Phase 2 edits |
| Backend pytest suite | NOT RUN |
| PostgreSQL migration execution | NOT RUN |
| Three-node 2PC commit/rollback/crash tests | NOT RUN |
| FDW integration tests | NOT RUN |
| Replication topology and lag tests | NOT RUN |
| Frontend TypeScript check | NOT RUN |
| Frontend production build | NOT RUN |
| Browser/mobile workflow tests | NOT RUN |
| Dependency lockfile generation | NOT RUN; package versions are pinned but npm lockfile is still required |
| VPS deployment / HTTPS / unrelated-site regression | NOT RUN |

No VPS services, PostgreSQL clusters, Nginx configuration or unrelated websites were changed during these repository edits.

## Remaining Phase 2 work

1. Generate and commit the frontend lockfile from a clean npm install, then verify the locked build.
2. Run backend tests and expand them to cover API authorization, migrations, node failure, custody ordering and real PostgreSQL behaviour.
3. Configure least-privilege migration and application database roles without exposing PostgreSQL publicly.
4. Implement and verify postgres_fdw foreign servers, mappings, foreign tables and bounded cross-city queries.
5. Define the final logical replication topology, monitoring, lag reporting, conflict policy and reseed procedure.
6. Extend fragmentation checks with an independent authoritative registry if the academic requirement demands proof of records missing from all fragments.
7. Add robust partial/unavailable states to all global dashboard, case, audit and database-inspection APIs.
8. Complete distributed transaction status visibility and run participant-failure and process-crash recovery tests.
9. Complete remaining investigation workflows, account provisioning and role-matrix coverage.
10. Run clean-clone backend/frontend checks and desktop/mobile browser verification before Phase 3 deployment.

Do not mark Phase 2 complete until its exit conditions in PROJECT_PLAN.md are satisfied with recorded test evidence.
