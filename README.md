# PAK-TRACE
## Inter-City Crime Investigation and Distributed Intelligence System

**Project owner:** Dua Fatima  
**University:** DHA Suffa University  
**Programme:** BS Computer Science, BS-CS-5C  
**Course:** Advance Database Management  
**Course reference:** CS-3102-CS-261-BS-CS-5C

PAK-TRACE is an academic investigation-management application designed to demonstrate how three independent city databases can support local case work and cross-city intelligence without pretending they are one shared database.

| Node | City | PostgreSQL port |
|---|---|---:|
| Node 1 | Lahore | 5541 |
| Node 2 | Karachi | 5542 |
| Node 3 | Islamabad | 5543 |

Each node owns its local records. The target design uses postgres_fdw for selected cross-city reads, logical replication for explicitly selected shared data, and PostgreSQL prepared transactions for distributed commit demonstrations. The application must display verified database state, not simulated status labels.

## Current status

PR #1 is the active draft implementation. Phase 1 handover is complete and Phase 2 implementation is in progress on the same branch. The branch now includes checksum-verified SQL migrations, node-bound sessions, people/evidence directories, append-only custody transfers, a durable decision journal and recovery controls for prepared transactions, a database lab, observed-fragment verification and opt-in fictional demo data. These changes have not yet been executed against the VPS databases or verified by a local test/build run. FDW, final replication topology, an independent completeness registry, remaining workflows and release verification are still outstanding.

The host already has three PostgreSQL 16 city clusters and a Lahore-to-Karachi logical replication smoke test was previously observed. This does not establish that the complete distributed design is implemented or currently healthy. See docs/PROJECT_HISTORY.md and docs/OPERATIONS.md.

## Documentation

- [Project plan](docs/PROJECT_PLAN.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Database design](docs/DATABASE_DESIGN.md)
- [API contract](docs/API_CONTRACT.md)
- [Repository file map](docs/FILE_MAP.md)
- [Operations and VPS deployment](docs/OPERATIONS.md)
- [Security and code quality](docs/SECURITY_AND_QUALITY.md)
- [Verification and presentation](docs/VERIFICATION_AND_PRESENTATION.md)
- [Phase 2 implementation status](docs/PHASE2_STATUS.md)
- [Project history](docs/PROJECT_HISTORY.md)
- [Agent instructions](AGENTS.md)

## Intended stack

- Frontend: React, TypeScript and Vite
- Backend: Python 3.12, FastAPI and Psycopg
- Data: three independent PostgreSQL 16 instances
- Database mechanisms: horizontal and derived fragmentation, logical replication, postgres_fdw, MVCC, row locking, prepared transactions, failure detection and recovery
- Delivery: GitHub source, Linux VPS deployment, automated tests and documented presentation checks

## Data policy

All people, cases, evidence, locations, identifiers and investigative events must be fictional. This project is for academic demonstration, not operational policing. Never enter real criminal records or personal data. Never commit credentials, private keys, production environment files or database dumps containing secrets.

## Engineering rules

- Fix and refactor existing code rather than adding duplicate layers.
- Remove obsolete code when a feature is replaced. Do not keep dead paths for hypothetical future use.
- Keep business logic out of UI components and database-specific logic behind explicit service/repository boundaries.
- Verify distributed operations against actual node data and transaction state.
- Do not label a node, replication worker, transaction or recovery action healthy unless it was checked.
- Preserve unrelated services and configuration on shared infrastructure.
- Do not impose artificial device or user caps in application logic. Host capacity, connection capacity and throughput remain finite and must be measured.

Academic reports, slides, screenshots and viva material must describe the implementation that exists and has been tested. Never invent test results or performance figures.