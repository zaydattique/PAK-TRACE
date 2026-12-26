# Security and Code Quality

## Security model

PAK-TRACE is an academic demonstration using fictional data. It is not an operational law-enforcement platform and must not store real criminal records or personal information.

### Authentication and authorization

- Passwords are hashed with bcrypt using 12 cost rounds. The API enforces bcrypt's 72-byte input limit. Plaintext and reversible password storage are prohibited.
- Authentication tokens have explicit expiry and are bound to the city node where the account was verified. A node outage returns an unavailable response instead of checking an unrelated node and risking an ID collision.
- Authorization is enforced in FastAPI services, not only by hiding frontend controls.
- Roles are least-privilege: administrator, investigator and read-only reviewer.
- Sensitive operations such as role changes, evidence custody changes, ownership transfer and prepared-transaction recovery require explicit permissions. Custody transfers append events and lock the evidence row while selecting the previous handler.
- Role tests cover sensitive administrator-only operations and read-only reviewer restrictions. Expand the role matrix whenever protected routes change; do not assume untested routes are covered.

### Input and output

- Validate request bodies, query parameters, identifiers and pagination.
- Use parameterized SQL. Never concatenate untrusted input into SQL statements.
- Return FastAPI error responses with structured details for partial-node and distributed-transaction failures. Never expose stack traces, SQL text, credentials or internal paths. A single versioned error envelope is not yet implemented.
- Apply bounded result limits to list and cross-node search endpoints. Cursor pagination is not implemented.
- Escape user-supplied text at rendering boundaries and avoid unsafe HTML injection.

### Secrets and network

- Environment files, passwords, signing keys, FDW credentials and database connection strings must never be committed.
- Bind application and database services to loopback behind the reverse proxy.
- HTTPS is required for public presentation access.
- Run the API with a dedicated non-superuser application role and use separate administrative and replication logins. The current deployment has one app login per city rather than distinct database logins per application role. Do not run the API as the PostgreSQL superuser.
- CORS must allow only the actual frontend origin(s).
- Do not log passwords, tokens, secret connection parameters or sensitive request bodies.

### Auditability

Audit events currently record actor ID/name, action, entity type/ID, detail and timestamp. The application role has INSERT/SELECT but no UPDATE/DELETE privilege on audit_events or evidence_custody_events, enforcing append-only history at the database privilege layer. Outcome and request-correlation fields are not yet part of the schema. Audit records must not contain passwords, tokens or unnecessary personal data.

## Code health rules

- Prefer correcting the existing module over adding a second implementation of the same feature.
- When replacing a feature, remove obsolete code, routes, components, dependencies, styles and tests that no longer apply.
- No dead compatibility branches without a documented, tested migration need.
- No placeholder buttons, fake charts, fabricated node status, sample success responses in production paths or hard-coded counts presented as live data.
- Keep types strict and API contracts explicit.
- Keep database migrations, tests and application changes in the same change set when schema behaviour changes.
- Centralize configuration validation and fail startup when required settings are missing or unsafe.
- Avoid broad exception swallowing. Log actionable diagnostics without leaking secrets.
- Keep dependencies maintained and remove unused dependencies.
- Do not suppress lint, type or test failures to make a build appear green.

## UI requirements

- Professional, restrained interface with a clear information hierarchy.
- Mobile-first responsive layouts and consistent spacing.
- No gradients, decorative eyebrow labels, generic AI-style copy, guidance filler, page numbers or unnecessary dashboard decoration.
- No em dashes in interface copy or project documentation.
- Use concise, specific labels based on actual domain actions.
- Keep loading, empty, success and failure states truthful and accessible.
- Do not use disabled placeholder features. A visible action must work or not be presented.
- Maintain keyboard navigation, visible focus, readable contrast and accessible form labels.

## Privacy and academic use

Use fictional names and records only. Clearly label seeded content as fictional. Do not integrate external personal-data sources. Do not imply that the system establishes guilt, validates evidence for court, or replaces professional investigative procedures.