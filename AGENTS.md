# Repository Instructions

## Project context

PAK-TRACE is Dua Fatima's academic Advance Database Management project at DHA Suffa University. It demonstrates an inter-city investigation workflow over three independent PostgreSQL 16 databases. It is an academic demonstration only. Use fictional records and never add real criminal or personal data.

## Source of truth

- Read README.md first, then docs/PROJECT_PLAN.md.
- Read docs/ARCHITECTURE.md, docs/DATABASE_DESIGN.md, docs/API_CONTRACT.md, docs/OPERATIONS.md, docs/SECURITY_AND_QUALITY.md and docs/VERIFICATION_AND_PRESENTATION.md before changing system behaviour.
- Read docs/FILE_MAP.md to locate implementation and docs/PROJECT_HISTORY.md for verified repository history.
- The open pull request is the active delivery branch. Continue on implementation/core and PR #1. Do not create a replacement PR.
- Re-fetch origin/main and compare it with the PR head before substantial edits. Do not assume an old SHA is current.

## Engineering requirements

1. Preserve three-node ownership: Lahore 5541, Karachi 5542 and Islamabad 5543. Database listeners remain private to the host.
2. Treat the actual database state as authoritative. Never fake node health, replication status, FDW results, transaction outcomes, counts or recovery success.
3. Parameterize SQL values. PostgreSQL utility statements that do not support bind parameters need a safe, narrowly validated identifier/literal strategy. Never interpolate untrusted input.
4. Enforce authorization in the API. Frontend visibility is not access control.
5. Keep schema migrations, backend changes, frontend changes and tests consistent in one change set.
6. Correct existing modules instead of adding duplicate routes or parallel implementations. Remove obsolete code when replacing a feature.
7. Use fictional, deterministic seed data. Do not commit credentials, environment files, private keys, database dumps or real personal data.
8. Keep desktop and mobile workflows functional. No placeholder controls, dead-end navigation or decorative fake metrics.
9. Preserve all unrelated services on the shared VPS. No broad process kills, global upgrades, destructive cleanup or edits to other sites.
10. Do not claim checks passed unless they were actually run. Record command, commit SHA, result and evidence.

## Workflow

- Inspect the existing code and tests before editing.
- Make the smallest coherent change that completes the requirement.
- Add or update tests for changed behaviour.
- Run formatting, lint, type checks, unit/integration tests and production builds where available.
- Review the final diff for secrets, dead code, accidental unrelated changes and documentation drift.
- Update relevant docs and project history in the same PR.
- Keep PR #1 open until acceptance criteria and verification are satisfied. Do not merge or deploy merely because a commit exists.

## Current implementation and verification boundaries

- The application now has city-bound sessions, administrator user provisioning, reviewer read-only access, case/person/evidence/custody/assignment/note/audit workflows and live global directories.
- The admin-only Database Lab exposes FDW queries, actual replication checks, fragmentation registry checks, MVCC/row-lock tests, prepared transaction inspection and 2PC recovery.
- Migrations 001–007 are checksum-tracked. Bootstrap uses separate admin URLs, provisions restricted app and pg_monitor logins, configures FDW, and configures the Lahore reference publication with Karachi/Islamabad subscribers. The runtime API uses only app and monitoring URLs; never add bootstrap administrator URLs to the systemd runtime environment.
- The app login cannot UPDATE or DELETE audit_events or evidence_custody_events. It has DELETE only on the concurrency probe table for cleanup.
- The case_registry is separate from the cases table and detects a missing case row while its registry row survives. It is co-located on the owner city node and cannot detect total loss of that entire database.
- Logical replication is intentionally limited to reference_catalog. Case fragments, people, evidence, assignments, custody and notes remain locally owned and are not replicated.
- Phase 2 automated verification passed on commit 73c319182f084fce4eb55217feb8c3a70e1afc80 (GitHub Actions run 301): 39 backend tests against three independent PostgreSQL 16 clusters and frontend TypeScript/production build. Re-run the full workflow after any subsequent code change; do not reuse this pass for a newer head.
- Automated integration tests simulate database connection refusal and 2PC recovery from a surviving participant. They do not replace manual browser/device testing or a full production network-partition exercise.
- No end-to-end live VPS deployment, HTTPS validation, unrelated-site regression, manual physical-device/browser review or multi-device presentation verification has been completed. These are Phase 3 requirements.

## Definition of done

A task is done only when implementation, tests, docs and acceptance evidence agree. If a check cannot be run, mark it NOT RUN and state why. Never substitute a claim or screenshot for a test.