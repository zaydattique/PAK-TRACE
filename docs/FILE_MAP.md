# Repository File Map

This map describes the current implementation branch. Update it whenever a major module is added, moved or removed.

## Root

| Path | Responsibility |
|---|---|
| README.md | Project identity, current status, documentation index and engineering principles |
| AGENTS.md | Instructions for contributors and future coding agents |
| .env.example | Names and example shapes of required local environment settings; contains no real credentials |
| .gitignore | Excludes local secrets, environments, build output and caches |
| Makefile | Shortcuts for setup, API development and frontend build |

## Backend

- backend/migrations/: ordered, checksum-verified PostgreSQL schema migrations.
- backend/app/seed_demo.py: opt-in deterministic fictional seed data for all three cities.
- scripts/vps-preflight.sh: read-only shared-host deployment preflight.
- docs/PHASE3_DEPLOYMENT.md: isolated VPS release, verification and rollback runbook.
- deploy/paktrace-runtime.env.example: runtime-only environment template with app and monitoring URLs, excluding bootstrap administrator credentials.
- backend/app/fdw.py: postgres_fdw foreign server, mapping, foreign schema and global view setup.
- backend/app/replication.py: Lahore reference publication and Karachi/Islamabad subscription setup.
- backend/migrations/: ordered schema migrations, including concurrency lab, assignments, case registry and case-insensitive email index.
- backend/tests/test_database_integration.py: live PostgreSQL integration coverage for FDW, replication, 2PC, recovery, MVCC and assignments.
- backend/tests/test_case_registry_integration.py: verifies missing-fragment detection.
- scripts/provision-db-roles.py: creates dedicated application logins with restricted database privileges.
- .github/workflows/ci.yml: backend test and frontend build workflow.
- backend/tests/: backend security, configuration and migration unit tests.

## Backend

| Path | Responsibility |
|---|---|
| backend/app/main.py | FastAPI application, request models, routes, business workflows and health endpoints |
| backend/app/config.py | Environment loading and required configuration validation |
| backend/app/db.py | City allow-list and Psycopg connection/query helpers |
| backend/app/security.py | Password hashing, JWT creation/validation and role dependencies |
| backend/app/bootstrap.py | Initial schema creation and first administrator bootstrap |
| backend/requirements.txt | Python runtime dependencies |

Current route families: authentication, dashboard, cases, people linked to cases, evidence linked to cases, notes, audit, fragmentation counts, replication inspection and prepared-transaction inspection/actions. See API_CONTRACT.md for the current route inventory. The inventory describes code present, not a claim that every route is production-ready.

## Frontend

| Path | Responsibility |
|---|---|
| frontend/src/main.tsx | React application entry point |
| frontend/src/App.tsx | Current application shell, navigation, screens, forms and API interactions |
| frontend/src/style.css | Application layout, component styling and responsive breakpoints |
| frontend/package.json | Frontend scripts and package dependencies |
| frontend/tsconfig.json | TypeScript compiler configuration |
| frontend/vite.config.ts | Vite development/build configuration |
| frontend/index.html | Browser document entry point |

The current frontend is a single large App component. Refactor into focused components and API modules when completing Phase 2, without duplicating existing workflows.

## Deployment and scripts

| Path | Responsibility |
|---|---|
| scripts/bootstrap.sh | Creates the local Python virtual environment, installs backend dependencies and invokes schema bootstrap |
| scripts/dev.sh | Starts the local FastAPI development server on loopback port 18510 |
| scripts/build-frontend.sh | Installs frontend packages and creates the Vite production build |
| deploy/paktrace-api.service | Initial systemd service template for the API |
| deploy/nginx-paktrace.conf | Initial Nginx reverse-proxy/static-site template; example hostname must be replaced |

## Documentation

| Path | Responsibility |
|---|---|
| docs/PROJECT_PLAN.md | Phases, scope and acceptance criteria |
| docs/ARCHITECTURE.md | Runtime components, trust boundaries and distributed behaviour |
| docs/DATABASE_DESIGN.md | Nodes, ownership, fragmentation, replication, FDW, concurrency and 2PC design |
| docs/API_CONTRACT.md | Current route inventory and request/response conventions |
| docs/OPERATIONS.md | Existing host facts, deployment constraints and operator procedures |
| docs/SECURITY_AND_QUALITY.md | Security, privacy, UI and code-health requirements |
| docs/VERIFICATION_AND_PRESENTATION.md | Test strategy, demonstration sequence and academic deliverables |
| docs/PROJECT_HISTORY.md | Dated, SHA-linked record of project changes and verified observations |

## Where to work next

- API/business behaviour: backend/app/main.py and focused modules extracted from it.
- Database schema and repeatable upgrades: replace the current bootstrap-only approach with versioned migrations and update docs/DATABASE_DESIGN.md.
- UI workflows: frontend/src/App.tsx and frontend/src/style.css; split components/API client as part of coherent refactoring.
- Database feature tests: add a dedicated tests/database suite and isolated test configuration.
- Deployment automation: scripts/ and deploy/; keep all operations scoped to PAK-TRACE.
- Test evidence and presentation: docs/VERIFICATION_AND_PRESENTATION.md.