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

## Current known implementation limits

- The current frontend has overview, investigations, case detail, city network and activity views. People and Evidence top-level views are currently explanatory placeholders; actual creation is nested inside a case.
- Evidence registration creates an initial custody event, but a complete custody-transfer workflow is not yet implemented.
- Distributed transaction endpoints exist in the current baseline but require correction and real recovery tests before use. Do not use them against production data.
- The existing replication setup is only a Lahore-to-Karachi smoke test for the replication_demo table. It is not the final application replication design.
- postgres_fdw, full fragmentation verification, cross-city query completeness and controlled partition recovery remain to be implemented and tested.
- No end-to-end deployment or live multi-device verification has been completed.

## Definition of done

A task is done only when implementation, tests, docs and acceptance evidence agree. If a check cannot be run, mark it NOT RUN and state why. Never substitute a claim or screenshot for a test.