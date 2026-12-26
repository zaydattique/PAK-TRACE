# Security and Code Quality

## Security model

PAK-TRACE is an academic demonstration using fictional data. It is not an operational law-enforcement platform and must not store real criminal records or personal information.

### Authentication and authorization

- Passwords are stored using a modern password hashing algorithm supported by a maintained library. Plaintext and reversible password storage are prohibited.
- Authentication tokens have explicit expiry and are bound to the city node where the account was verified. A node outage returns an unavailable response instead of checking an unrelated node and risking an ID collision.
- Authorization is enforced in FastAPI services, not only by hiding frontend controls.
- Roles are least-privilege: administrator, investigator and read-only reviewer.
- Sensitive operations such as role changes, evidence custody changes, ownership transfer and prepared-transaction recovery require explicit permissions. Custody transfers append events and lock the evidence row while selecting the previous handler.
- Every protected endpoint has authorization tests.

### Input and output

- Validate request bodies, query parameters, identifiers and pagination.
- Use parameterized SQL. Never concatenate untrusted input into SQL statements.
- Return stable error shapes without stack traces, SQL text, credentials or internal paths.
- Apply pagination to list and cross-node search endpoints.
- Escape user-supplied text at rendering boundaries and avoid unsafe HTML injection.

### Secrets and network

- Environment files, passwords, signing keys, FDW credentials and database connection strings must never be committed.
- Bind application and database services to loopback behind the reverse proxy.
- HTTPS is required for public presentation access.
- Use least-privilege PostgreSQL roles per application function. Do not run the API as the PostgreSQL superuser.
- CORS must allow only the actual frontend origin(s).
- Do not log passwords, tokens, secret connection parameters or sensitive request bodies.

### Auditability

Audit events record actor, action, target, timestamp, outcome and relevant request correlation identifier. Audit history is append-only through application permissions. Audit records must not contain passwords, tokens or unnecessary personal data.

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