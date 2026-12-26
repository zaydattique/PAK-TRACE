# API Contract

This is the route inventory in the current implementation branch. It is a working baseline, not a guarantee that all endpoints are secure or production-ready. The Phase 2 implementation must add automated contract tests and update this document when behaviour changes.

## Conventions

- API prefix: /api
- Request and response bodies: JSON unless stated otherwise.
- Protected routes use a Bearer JWT in the Authorization header.
- Login returns an access token and a user summary. The token is bound to the city node where the account was verified; if that node is unavailable, authenticated requests return 503 rather than silently authenticating against a different node.
- City identifiers are lowercase: lahore, karachi, islamabad.
- Database writes must target the case's authoritative city node.
- Errors currently use FastAPI HTTP error responses. Phase 2 should standardize a stable error envelope without exposing SQL, credentials or stack traces.
- Lists must be paginated and have explicit maximum limits.

## Authentication

| Method | Path | Access | Current purpose |
|---|---|---|---|
| POST | /api/auth/login | Public | Verify email/password and issue a bearer token |
| GET | /api/auth/me | Authenticated | Return the current account |

Login request fields: email, password. Successful response fields: access_token, token_type and user. Login checks the city databases in order and issues a token bound to the node where the account was verified. The bootstrap runner verifies that the seeded administrator ID matches across all three nodes. General account provisioning and synchronization for other roles remain outstanding.

## Dashboard and health

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/health | Public | Check connectivity/version for each configured city database |
| GET | /api/dashboard | Authenticated | Aggregate case, evidence and people counts and recent cases |

Health is a connectivity probe only. It does not currently prove replication, FDW, schema compatibility or transaction readiness.

## Investigations

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/cases | Authenticated | List cases across all nodes or one selected city; optional q, status and limit filters |
| POST | /api/cases | Admin, investigator | Create a case on its owning city node |
| GET | /api/cases/{case_id}?city={city} | Authenticated | Return case, people, evidence, custody history, notes and recent events |
| PATCH | /api/cases/{case_id}/status?city={city}&status={status} | Admin, investigator | Change case status |
| POST | /api/cases/{case_id}/people?city={city} | Admin, investigator | Add a person record to a case |
| POST | /api/cases/{case_id}/evidence?city={city} | Admin, investigator | Register evidence and its initial custody event |
| POST | /api/cases/{case_id}/notes?city={city} | Admin, investigator | Add an investigation note |
| GET | /api/people | Authenticated | Search people associations across city nodes; reports unavailable nodes |
| GET | /api/evidence | Authenticated | Search evidence across city nodes and show current custody handler; reports unavailable nodes |
| POST | /api/evidence/{evidence_id}/custody?city={city} | Admin, investigator | Append an evidence custody transfer; prior events are not overwritten |

Case creation fields: title, case_number, city, category, priority and summary. Person fields: full_name, relationship, phone and details. Evidence fields: title, evidence_type, reference_code and description. Note fields: body.

## Audit and database inspection

| Method | Path | Access | Current purpose |
|---|---|---|---|
| GET | /api/audit | Authenticated | Return recent audit events; optional city and limit |
| GET | /api/database/fragmentation | Authenticated | Return per-node counts for cases, case_people and evidence |
| GET | /api/database/fragmentation/verify | Authenticated | Check node ownership, observed fragment disjointness, derived-parent integrity and union counts; documents its inability to detect records missing from every node |
| GET | /api/database/fdw?kind=cases%7Cpeople%7Cevidence | Authenticated | Run bounded source-attributed cross-city reads through the available FDW coordinator; returns partial/unavailable nodes |
| GET | /api/database/replication/verify | Authenticated | Compare actual reference_catalog rows on Karachi/Islamabad with Lahore and report subscription worker state |
| GET | /api/database/replication | Authenticated | Inspect PostgreSQL publications, subscriptions and workers with per-node unavailable states |

The fragmentation route currently returns counts only. It is not yet a completeness, disjointness or reconstruction proof. Replication inspection remains a raw catalog view and needs robust unavailable-node handling and interpretation.

## Distributed transaction laboratory

| Method | Path | Access | Current purpose |
|---|---|---|---|
| POST | /api/distributed/two-phase-commit | Admin | Attempt a prepared transaction across selected nodes |
| GET | /api/distributed/prepared | Admin | Inspect pg_prepared_xacts on each node with per-node unavailable states |
| GET | /api/distributed/transactions | Admin | Inspect durable coordinator journal entries and in-doubt decisions |
| POST | /api/distributed/recover?city={city}&gid={gid}&decision={commit\|rollback} | Admin | Attempt recovery of one prepared transaction |

The implementation now records a durable coordinator decision before participant finalization. PREPARE/COMMIT/ROLLBACK PREPARED statements use a fixed command allowlist and safely quoted GIDs outside transaction blocks. Recovery is coordinator-led and cannot override a durable decision; an interrupted prepare may only be rolled back. This code has not yet been exercised against PostgreSQL, so it is not approved for presentation until integration and crash-recovery tests pass.

## Remaining Phase 2 contract work

1. Standardize response schemas and error codes.
2. Add pagination cursors or bounded page/limit semantics to every collection.
3. Add role matrix tests for every protected route.
4. Add evidence custody history read and transfer endpoints with append-only events.
5. Add assignments and case ownership validation if included in the final scope.
6. Add cross-city query endpoints that report complete, partial or unavailable sources explicitly.
7. Add distributed-operation status and recovery endpoints backed by durable coordinator state.
8. Add OpenAPI snapshot/contract tests and keep this file synchronized with the generated API.