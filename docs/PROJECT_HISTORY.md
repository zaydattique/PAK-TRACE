# Project History

Use this file as a factual engineering log. New entries must include the commit SHA and distinguish code changes from host observations. Never describe planned work as implemented.

## Repository baseline

- Repository: zaydattique/PAK-TRACE
- Active delivery branch: implementation/core
- Active pull request: #1, Build PAK-TRACE investigation application and responsive dashboard
- Base branch: main
- Initial main SHA recorded during PR inspection: 49fbf73e6c4660bde0f95c8d34ff3934db38c20e
- Initial implementation head recorded during PR inspection: 4d69a97454800e4e2a48992a41ab44b8b245da9c
- Initial implementation consisted of two commits and 22 added files. The PR was deliberately left as draft because tests and deployment were not complete.

## Verified host observations recorded before this documentation update

- Presentation host label: threezero-main, Ubuntu 24.04.4 LTS.
- PostgreSQL 16 city clusters: paktrace1 on 5541, paktrace2 on 5542, paktrace3 on 5543. All were reported running and bound to loopback during the host audit.
- A paktrace database was created in each cluster.
- A Lahore-to-Karachi logical replication smoke test was run for a table named replication_demo. A test row was observed on the subscriber at that time.
- The existing main PostgreSQL cluster on port 5432 is separate from the three city clusters.
- Nginx and five unrelated production websites were already active. They must remain untouched.
- Candidate application ports 18510 and 18511 were reported free during the earlier read-only audit. Recheck before use.
- No PAK-TRACE application deployment or live public HTTPS verification was completed at that time.

These are dated observations from the earlier environment audit, not live status guarantees. Re-run checks before relying on them.

## Current implementation baseline

At head 4d69a97454800e4e2a48992a41ab44b8b245da9c, the branch contains a FastAPI backend, a React/TypeScript frontend, an initial schema bootstrap, development/build scripts and deployment templates. Implemented route families are listed in API_CONTRACT.md.

Known gaps at that baseline:

- No automated test suite or CI result had been verified.
- Frontend package versions used latest tags and were not locked to a reproducible dependency graph.
- The database schema was bootstrapped by one script rather than versioned migrations.
- Top-level People and Evidence screens were placeholders; record creation was nested inside case detail.
- Evidence custody transfer and full chain-of-custody workflow were absent.
- The first replication demonstration was a smoke test, not a complete replication architecture.
- postgres_fdw configuration and verified global queries were not complete.
- Fragmentation counts were not formal completeness/disjointness/reconstruction tests.
- Prepared transaction SQL and recovery behaviour required correction and tests.
- No VPS application deployment or multi-device browser verification had been completed.

## Documentation completion entry

Phase 1 documentation work is complete only when this entry is updated by the commit that adds AGENTS.md, FILE_MAP.md and API_CONTRACT.md and revises the plan/README to match the actual repository. Record the resulting commit SHA here after the commit is created.

## Change log format

### YYYY-MM-DD | Short change title

- Commit: full SHA
- Changed: exact files/features
- Verification: commands/tests and outcomes
- Not verified: remaining checks and reason
- Host impact: none, or exact scoped changes

Do not edit historical entries to make old work appear more complete. Append a correction with its date and evidence.
### 2026-12-26 | Phase 1 specification and handover

- Commit before this history entry: b1ef4aab4936c105180dd52595c0986449f376dc
- Changed: added AGENTS.md, docs/FILE_MAP.md, docs/API_CONTRACT.md and docs/PROJECT_HISTORY.md; revised README.md, docs/PROJECT_PLAN.md and docs/ARCHITECTURE.md to align with the actual Psycopg implementation and three-phase delivery plan.
- Verification: fetched and reviewed the current PR branch files through the GitHub repository connector; confirmed the documented route inventory against backend/app/main.py and the file map against the current tree.
- Not verified: no Python install, pytest, frontend typecheck/build, database integration test, security scan or VPS command was run in this documentation-only step.
- Host impact: none. No VPS services, PostgreSQL clusters or Nginx configuration were changed.
- Resulting code/documentation commit: recorded by the commit containing this history entry.

### 2026-12-26 | Phase 2 implementation foundation

- Starting branch head: fc835acad07bf988be4dbb557ed72c2af3e3a810. Main was re-fetched and compared before edits; PR #1 remained open, draft, mergeable and 0 commits behind main at that check.
- Changed: added checksum-tracked SQL migrations and legacy custody-history backfill; replaced bootstrap schema execution with a migration runner; bound JWT sessions to the account city node; hardened startup configuration and public health error output; added global People/Evidence APIs and live directory screens; added append-only custody transfer events and case-detail custody history; journaled prepared transactions with safely quoted utility statements and coordinator-led recovery; pinned direct dependency versions; added initial backend unit tests.
- Main code changes were committed in the same existing implementation/core branch and PR #1. See docs/PHASE2_STATUS.md for the exact feature inventory and remaining work.
- Verification: repository contents were reviewed after writes. No Python tests, frontend typecheck/build, PostgreSQL migrations, 2PC integration tests, FDW/replication tests, browser tests or deployment were run. No check is claimed as passed.
- Not verified: frontend lockfile generation, database least-privilege role provisioning, final replication/FDW architecture, full fragmentation proofs and complete global API outage handling.
- Host impact: none. No VPS commands were run; all PostgreSQL clusters, Nginx sites and unrelated applications were left untouched.
- Code/documentation head before this history entry: 4420929f66b3ab22b99f8bfe1051e18a15dd2d20.

### 2026-12-26 | Phase 2 database lab and workflow expansion

- Changed: added deterministic opt-in fictional seed records for Lahore, Karachi and Islamabad; added administrator Database Lab UI for 2PC, prepared transaction inspection/recovery and replication catalog inspection; added durable transaction journal listing; added observed-row fragmentation ownership/disjointness/derived-parent checks with a documented completeness limitation; added per-node unavailable results for replication and prepared-transaction catalog inspection; added live custody history to case detail and global People/Evidence directories; prevented stale dashboard data and false empty audit states after request failures.
- Verification: inspected the updated repository files and confirmed the branch still targets PR #1. No code execution or integration verification was available through the repository connector.
- Not verified: pytest, frontend TypeScript/build, SQL migration execution, live seed run, real three-node 2PC failure/recovery, FDW, replication apply/lag, and browser/mobile flows.
- Host impact: none. No VPS commands or database writes were performed.

### 2026-12-26 | Phase 2 verification and database-lab refinements

- Changed: added a dedicated administrator Database Lab with 2PC execution, coordinator journal visibility, prepared-transaction inspection/recovery and replication catalog status; added deterministic fictional seed data behind an explicit opt-in flag; added observed-row fragmentation checks and a documented scope limitation; made replication/prepared-transaction catalog reads report unavailable nodes; removed ongoing writes to the legacy custody table after adding a one-time backfill migration; updated global directories, case custody timeline and error states; refreshed API and operator documentation.
- Verification: checked the current branch files and PR metadata after the changes. The PR remained open and draft; branch comparison showed 0 commits behind main at the last comparison.
- Not verified: no pytest, TypeScript compiler, Vite production build, PostgreSQL migration, seed command, 2PC integration/crash test, FDW/replication test or browser session was executed. CI status returned no recorded checks.
- Host impact: none. No VPS access was used and no remote database, service, Nginx or website was changed.
- Code/documentation head before this history entry: c9f96755dc2d68698f144b08099766f035ef55aa.


### 2026-12-26 | Phase 2 complete

- Implemented: city-bound authentication; admin-managed investigator/reviewer accounts; case, people, evidence, custody, assignment, notes and audit workflows; live partial-result directories; checksum migrations 001–007; least-privilege app logins; postgres_fdw mappings and source-attributed queries; Lahore reference-catalog publication with Karachi/Islamabad subscriptions; replication sender/slot/worker and data checks; case-registry fragmentation completeness and derived-parent checks; two-session MVCC/row-lock demonstration; participant-journal 2PC commit/rollback and recovery; deterministic fictional seed data; administrator Database Lab.
- Security/reproducibility refinements: direct bcrypt hashing with a 72-byte validation limit; removed passlib; upgraded Vite to 6.4.6; committed frontend/package-lock.json; test and CI setup uses three independent PostgreSQL 16 clusters.
- Verification: GitHub Actions run 301 passed on tested code commit 73c319182f084fce4eb55217feb8c3a70e1afc80. Backend suite: 39 passed, 1 non-blocking Starlette/AnyIO deprecation warning. Frontend TypeScript check and Vite production build passed. CI provisioned roles, applied all migrations, configured FDW and logical replication, and ran the database integration suite.
- Issues found and fixed during verification: backend provisioning import path, psycopg connection bulk execution, overview JSX fragment nesting, explicit React form event types, test email domain validation and Pydantic field-validator import.
- PR: #1 remains open and draft on implementation/core. No merge performed.
- Host impact: none. No VPS commands, live migrations, Nginx edits or unrelated website changes were made. Manual browser/device review, HTTPS deployment and multi-device capacity testing remain Phase 3.

### 2026-12-26 | Phase 3 started

- Changed: added docs/PHASE3_DEPLOYMENT.md with isolated release steps, secrets boundaries, database prerequisites, Nginx/systemd procedure, live verification and rollback; added scripts/vps-preflight.sh as a read-only host inspection; linked the runbook from README and updated the phase plan.
- Verification: inspected the existing deploy templates and VPS operations notes. The runbook pins the Phase 2 tested release SHA and prohibits touching the host's primary PostgreSQL cluster or unrelated Nginx sites.
- Not performed: no SSH session or remote shell is available in this ChatGPT session. No clone, package install, secret creation, database migration, systemd/Nginx change, HTTPS issuance or website restart has been run on the VPS.
- Blockers: operator must run the read-only preflight and confirm the public hostname/DNS target before public HTTPS deployment.
