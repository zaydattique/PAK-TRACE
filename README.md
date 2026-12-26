# PAK-TRACE
## Inter-City Crime Investigation and Distributed Intelligence System

**Project owner:** Dua Fatima  
**University:** DHA Suffa University  
**Programme:** BS Computer Science, BS-CS-5C  
**Course:** Advance Database Management  
**Course reference:** CS-3102-CS-261-BS-CS-5C

PAK-TRACE is an academic investigation-management system demonstrating how three independent city databases can support local case work and cross-city intelligence without treating the databases as one shared database.

| Node | City | PostgreSQL port |
|---|---|---:|
| Node 1 | Lahore | 5541 |
| Node 2 | Karachi | 5542 |
| Node 3 | Islamabad | 5543 |

Each node owns its local records. Cross-city reads use PostgreSQL foreign data wrappers. Logical replication is reserved for explicitly selected replicated data. Distributed commit exercises use PostgreSQL prepared transactions. The application must display verified database state, not simulated status labels.

## Project status

Documentation-first setup is in progress. The shared VPS already has three PostgreSQL 16 clusters and a verified Lahore-to-Karachi logical replication path for an initial replication table. This does not mean the full application or all distributed workflows are complete. Completion claims must be backed by tests and live verification.

## Documentation

- [Project plan](docs/PROJECT_PLAN.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Database design](docs/DATABASE_DESIGN.md)
- [Operations and VPS deployment](docs/OPERATIONS.md)
- [Security and code quality](docs/SECURITY_AND_QUALITY.md)
- [Verification and presentation](docs/VERIFICATION_AND_PRESENTATION.md)

## Intended stack

- Frontend: React, TypeScript, Vite and Tailwind CSS
- Backend: Python 3.12, FastAPI, SQLAlchemy and Psycopg
- Data: three independent PostgreSQL 16 instances
- Database outcomes: horizontal and derived fragmentation, logical replication, postgres_fdw, MVCC, row locking, prepared transactions, failure detection and recovery
- Delivery: GitHub source, Linux VPS deployment, automated tests and documented presentation checks

## Data policy

All people, cases, evidence, locations, identifiers and investigative events are fictional. This project is for academic demonstration, not operational policing. Never enter real criminal records or personal data. Never commit credentials, private keys, production environment files or database dumps containing secrets.

## Engineering rules

- Fix and refactor existing code rather than adding duplicate layers.
- Remove obsolete code when a feature is replaced. Do not keep dead paths for hypothetical future use.
- Keep business logic out of UI components and database-specific logic behind explicit service/repository boundaries.
- Verify distributed operations against actual node data and transaction state.
- Do not label a node, replication worker, transaction or recovery action healthy unless it was checked.
- Preserve unrelated services and configuration on shared infrastructure.
- Do not impose artificial device or user caps in application logic. Host capacity, connection capacity and throughput remain finite and must be measured.

Academic reports, slides, screenshots and viva material must describe the implementation that exists and has been tested. Never invent test results or performance figures.