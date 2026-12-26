# System Architecture

## Overview

PAK-TRACE uses a browser client, a FastAPI application service and three independent PostgreSQL 16 city databases. The application service coordinates user-facing workflows. PostgreSQL is responsible for transactions, constraints, row locking, replication and remote data access.

```text
Desktop / mobile browsers
          |
        HTTPS
          |
     Nginx reverse proxy
          |
 React static application
          |
        /api/*
          |
      FastAPI service
       /   |   \
      /    |    \
 Lahore Karachi Islamabad
 PG 5541  PG 5542  PG 5543
      \    |    /
       postgres_fdw
   selected cross-city reads

Logical replication: explicit publication/subscription paths
2PC: PostgreSQL prepared transactions across participating nodes
```

## City nodes and ownership

| Node | City | Local ownership |
|---|---|---|
| 1 | Lahore | Lahore-assigned cases and their locally owned records |
| 2 | Karachi | Karachi-assigned cases and their locally owned records |
| 3 | Islamabad | Islamabad-assigned cases and their locally owned records |

The exact fragment predicates are defined in DATABASE_DESIGN.md. A record has one authoritative home node. Cross-city references must not create competing owners.

## Application boundaries

### Frontend

React and TypeScript provide the dashboard and investigation workflows. UI components render API state and submit user actions. They do not connect directly to PostgreSQL or implement authorization decisions. Vite produces the static production assets.

### Backend

FastAPI provides authentication, request validation, authorization, business workflows and database coordination. Psycopg is the database driver used by the current implementation, including PostgreSQL-specific inspection and transaction operations. The current backend does not use SQLAlchemy. Database credentials remain server-side.

### Database

Each city node is an independent PostgreSQL 16 cluster and database. The bootstrap runner applies ordered SQL migrations and stores SHA-256 checksums in schema_migrations. An applied migration cannot be silently edited. Least-privilege application and migration database roles remain to be configured and verified. Cross-node access is explicitly configured and restricted. Database writes must target the authoritative home node.

## Distributed database mechanisms

- **Horizontal fragmentation:** city-owned case data is partitioned by a documented city/home-node predicate.
- **Derived fragmentation:** dependent records such as evidence and case-person associations follow the ownership of their parent case.
- **Logical replication:** only designated shared/reference or replicated datasets are published. Replication is asynchronous; the UI must show lag and last verified state rather than imply synchronous consistency.
- **FDW:** remote tables are exposed through postgres_fdw for selected global read queries. Remote write routing must be explicit.
- **Local autonomy:** a node can perform allowed operations on locally owned data when another node is unavailable. Cross-city operations must report partial/unavailable results accurately.
- **Concurrency:** PostgreSQL MVCC and row-level locks provide real concurrent update behaviour. Conflicts are returned as explicit application outcomes.
- **Two-phase commit:** the lab uses PostgreSQL PREPARE TRANSACTION, COMMIT PREPARED and ROLLBACK PREPARED. Prepared transactions are recorded in a durable coordinator journal. The decision is committed before participants are finalized, and recovery is constrained by that decision. Crash-recovery behaviour still requires PostgreSQL integration tests.

## Consistency and failure model

The system is not a single strongly consistent distributed database. Each node commits its local transactions independently. Replication is asynchronous. FDW queries depend on remote node availability. Multi-node prepared transactions can remain in-doubt after coordinator failure and require explicit recovery.

Every distributed workflow must state:

1. Which node owns the record.
2. Which nodes participate.
3. Whether the operation is local, replicated or remote.
4. What happens if a participant is unavailable.
5. How the final state is verified.

## VPS deployment boundary

The presentation VPS already hosts unrelated production websites. PAK-TRACE must use dedicated service units, dedicated filesystem paths, dedicated database credentials and a separately managed Nginx site configuration. It must not edit shared website application directories or existing site configurations. PostgreSQL listeners remain loopback-only; only HTTPS is exposed publicly.

The current host observations and deployment constraints are recorded in OPERATIONS.md. Host sizing is not a substitute for application correctness, and the app must not claim unlimited physical capacity.