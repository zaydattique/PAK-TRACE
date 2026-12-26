# API Contract

This is the route inventory for the current implementation branch. It is a working contract and must be updated with any route or response change. Automated PostgreSQL integration tests are defined in backend/tests; the GitHub Actions run status is tracked in docs/PHASE2_STATUS.md.

## Conventions

- API prefix: /api
- Request and response bodies: JSON unless stated otherwise.
- Protected routes use a Bearer JWT in the Authorization header.
- Login returns an access token and a user summary. The token is bound to the city node where the account was verified; if that node is unavailable, authenticated requests return 503 rather than silently authenticating against a different node.
- City identifiers are lowercase: lahore, karachi, islamabad.
- Database writes must target the case's authoritative city node.
- Errors use FastAPI HTTP responses. Structured error details are used for partial-node and distributed-transaction failures; raw SQL, credentials and stack traces must never be returned.
- Cross-node list responses use bounded limits and return items, complete and unavailable_nodes where applicable. Cursor pagination is not implemented; collection limits remain explicit.

## Authentication

| Method | Path | Access | Current purpose |
|---|---|---|---|
| POST | /api/auth/login | Public | Verify email/password and issue a bearer token |
| GET | /api/auth/me | Authenticated | Return the current account |
| GET | /api/users | Admin | List city-bound accounts with partial-node metadata |
| POST | /api/users | Admin | Create an investigator or reviewer account on one city node after global email uniqueness checks |
| PATCH | /api/users/{user_id}/status?city={city} | Admin | Activate or deactivate an account; self-deactivation is blocked |

Login request fields: email, password. Successful response fields: access_token, token_type and user. Login checks the city databases in order and issues a token bound to the node where the account was verified. The bootstrap runner verifies that the seeded administrator ID matches across all three nodes. Investigator and reviewer accounts are provisioned on one selected city node and remain city-bound.

## Dashboard and health

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/health | Public | Check connectivity/version for each configured city database |
| GET | /api/dashboard | Authenticated | Aggregate case, evidence and people counts and recent cases; returns complete/unavailable-node metadata |

Health is a connectivity probe only. It does not currently prove replication, FDW, schema compatibility or transaction readiness.

## Investigations

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/cases | Authenticated | List cases across all nodes or one selected city; optional q, status and limit filters |
| POST | /api/cases | Admin, investigator | Create a case on its owning city node |
| GET | /api/cases/{case_id}?city={city} | Authenticated | Return case, people, evidence, assignments, custody history, notes and recent events |
| PATCH | /api/cases/{case_id}/status?city={city}&status={status} | Admin, investigator | Change case status |
| POST | /api/cases/{case_id}/people?city={city} | Admin, investigator | Add a person record to a case |
| POST | /api/cases/{case_id}/evidence?city={city} | Admin, investigator | Register evidence and its initial custody event |
| POST | /api/cases/{case_id}/notes?city={city} | Admin, investigator | Add an investigation note |
| POST | /api/cases/{case_id}/assignments?city={city} | Admin, investigator | Assign the case to an active investigator account |
| PATCH | /api/assignments/{assignment_id}/status?city={city}&status={active\|completed} | Admin, investigator | Complete or reopen an assignment |
| GET | /api/people | Authenticated | Search people associations across city nodes; reports unavailable nodes |
| GET | /api/evidence | Authenticated | Search evidence across city nodes and show current custody handler; reports unavailable nodes |
| POST | /api/evidence/{evidence_id}/custody?city={city} | Admin, investigator | Append an evidence custody transfer; prior events are not overwritten |

Case creation fields: title, case_number, city, category, priority and summary. Person fields: full_name, relationship, phone and details. Evidence fields: title, evidence_type, reference_code and description. Note fields: body.

## Audit and database inspection

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/audit | Authenticated | Return recent audit events; optional city and limit |
| GET | /api/database/fragmentation | Authenticated | Return per-node counts and unavailable states for cases, case_people and evidence |
| GET | /api/database/fragmentation/verify | Authenticated | Compare case fragments with the per-city case registry; check ownership, disjointness and derived-parent integrity |
| GET | /api/database/fdw?kind=cases%7Cpeople%7Cevidence | Authenticated | Run bounded source-attributed cross-city reads through the available FDW coordinator; returns partial/unavailable nodes |
| GET | /api/database/replication/verify | Admin | Compare actual reference_catalog rows on Karachi/Islamabad with Lahore and report publication, WAL sender, slot and apply-worker state |
| GET | /api/database/replication | Admin | Inspect PostgreSQL publications, subscriptions, apply workers, WAL senders and replication slots with per-node unavailable states |
| POST | /api/database/concurrency/demo?city={city} | Admin | Run a two-session repeatable-read snapshot and NOWAIT row-lock demonstration using an isolated probe row |

The fragmentation verification endpoint compares each city's cases with a separate case_registry table, checks ownership, disjointness, derived-parent integrity and union counts. It detects missing case rows while their registry entry survives; loss of the entire owner database still requires external backup evidence. FDW reads execute per source and preserve partial/unavailable states. Logical replication publishes only Lahore's reference_catalog to Karachi and Islamabad; authoritative case fragments remain local.

## Distributed transaction laboratory

| Method | Path | Access | Current purpose |
|---|---|---|---|
| POST | /api/distributed/two-phase-commit | Admin | Attempt a prepared transaction across selected nodes |
| GET | /api/distributed/prepared | Admin | Inspect pg_prepared_xacts on each node with per-node unavailable states |
| GET | /api/distributed/transactions | Admin | Inspect durable coordinator journal entries and in-doubt decisions |
| POST | /api/distributed/recover?city={city}&gid={gid}&decision={commit\|rollback} | Admin | Attempt recovery of one prepared transaction |

The implementation writes the transaction journal to every participant before prepare and records the commit/rollback decision across participant journals before finalization. PREPARE/COMMIT/ROLLBACK PREPARED statements use a fixed command allowlist and safely quoted GIDs outside transaction blocks. Recovery consults participant journals, can proceed from a surviving participant when the original coordinator is unavailable, and cannot override a durable decision. If no durable decision exists and any participant is unreachable, recovery waits rather than guessing. Integration tests exercise prepared commit, prepare-failure rollback, recovery of an interrupted prepare and recovery when the original coordinator database is unavailable. These passed in GitHub Actions run 247 on code commit 7c260b37499efe78604b08665bcca72760093aa8.

## Remaining Phase 2 contract work

1. Add cursor pagination if expected dataset sizes exceed current bounded limits.
2. Expand the role matrix to every protected route and add OpenAPI snapshot/contract tests.
3. Keep this file synchronized with generated OpenAPI and integration-test behaviour.