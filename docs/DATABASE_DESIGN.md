# Database Design

## PostgreSQL topology

Three independent PostgreSQL 16 clusters are provisioned on the presentation host:

| Node | City | Cluster | Port | Listener |
|---|---|---|---:|---|
| 1 | Lahore | paktrace1 | 5541 | 127.0.0.1 |
| 2 | Karachi | paktrace2 | 5542 | 127.0.0.1 |
| 3 | Islamabad | paktrace3 | 5543 | 127.0.0.1 |

Each cluster contains its own `paktrace` database. These ports are internal to the VPS and must not be opened to the public internet.

## Data ownership model

The authoritative city is stored on each case as a stable home-node identifier. City ownership must be immutable through ordinary case editing. A transfer of ownership, if implemented, must be a dedicated audited workflow that moves the parent and all derived records atomically or through an explicitly recoverable distributed workflow.

Core logical entities:

- users and roles
- city nodes
- cases
- persons
- case-person relationships
- evidence items
- evidence custody events
- investigation notes and activity events
- assignments
- audit events
- distributed transaction records used by the laboratory

Every table must have primary keys, foreign keys, appropriate unique constraints, check constraints and indexes. Use UTC timestamps. Store identifiers as stable UUIDs unless a documented database-specific requirement calls for another type.

## Fragmentation

### Primary horizontal fragmentation

Case rows are assigned by their authoritative home city:

- Lahore fragment: home_node = Lahore
- Karachi fragment: home_node = Karachi
- Islamabad fragment: home_node = Islamabad

The predicates must be mutually exclusive and collectively exhaustive for valid city values. Unknown or invalid home-node values are rejected by constraints.

### Derived fragmentation

Rows that belong to a case follow that case's home node. This includes case-person links, evidence records, custody events and case-scoped investigation activity. Each derived row stores or can enforce the parent case identifier and home-node identity. Database constraints and application validation prevent a dependent row from being written to a node that does not own its parent.

### Reconstruction checks

The verification suite must prove:
- **Completeness:** every valid case belongs to exactly one city fragment.
- **Disjointness:** no case identifier appears as an authoritative record on more than one city node.
- **Reconstruction:** unioning the three city fragments reproduces the global case set.
- **Derived integrity:** every dependent record has a valid parent on its owning node.
- **Count reconciliation:** per-node and reconstructed totals match expected seeded and test data.

These checks must query the databases. Hard-coded success values are prohibited.

## Logical replication

A deliberately selected dataset is published from a designated publisher and subscribed to by the relevant subscriber nodes. The first verified path is Lahore Node 1 to Karachi Node 2 for the initial `replication_demo` table. This is an infrastructure smoke test, not the final application replication design.

The implemented reference topology is one-way logical replication from Lahore to Karachi and Islamabad for public.reference_catalog only. Lahore is the sole publisher (paktrace_reference_pub); Karachi and Islamabad each subscribe with their own paktrace_reference_<city> subscription. The dedicated paktrace_repl login has REPLICATION and SELECT on the published table only. Initial copy is enabled and the table primary key supplies replica identity. The application verifies actual code/label/category/active rows against Lahore and displays subscriber worker state. The subscription is created by bootstrap and enabled on subsequent runs.

Authoritative case fragments, people, evidence, custody events, notes and audit history are deliberately not replicated. They remain writable only on their home city node. The reference catalog is a shared lookup dataset, so its single-writer conflict policy is Lahore-only. If a subscriber is rebuilt, recreate its subscription with copy_data=true after taking a database backup and confirming the subscriber reference table can be replaced. Do not manually edit subscriber rows.

The final design must continue to record publisher/subscriber health, apply-worker status, actual row comparison, slot health and a tested reseed procedure for the live host.

Do not replicate authoritative case fragments in a way that creates ambiguous write ownership.

## postgres_fdw and global queries

Each node receives only the foreign servers and user mappings it needs. Foreign tables are imported or declared through migrations. Global read views combine city-owned records with `UNION ALL` and preserve a `source_node` field.

Queries must have bounded pagination and validated filters. A missing remote node must produce an explicit partial/unavailable result, not an empty result presented as complete. Credentials for user mappings must be least-privilege and stored outside source control.

## MVCC and row locking

Concurrency demonstrations use actual overlapping database sessions. Tests must show:
- readers can observe committed snapshots under MVCC
- concurrent updates to the same row contend on a row lock
- `SELECT ... FOR UPDATE` serializes the protected workflow
- lock timeout/deadlock outcomes are handled and recorded
- no application-level fake lock status is used

## Two-phase commit and recovery

The distributed transaction lab must use PostgreSQL prepared transactions. It must:
1. Begin transactions on participating nodes.
2. Apply the same logical operation with a stable transaction identifier.
3. Prepare each participant with a unique GID.
4. Record coordinator state durably.
5. Commit prepared participants only after all required prepares succeed.
6. Roll back prepared participants when the protocol decides to abort.
7. Detect in-doubt prepared transactions after a simulated coordinator interruption.
8. Provide a controlled recovery action and verify final participant state.

The `max_prepared_transactions` setting must be positive on participating nodes. Prepared transactions must never be left indefinitely without a visible recovery path. Recovery actions require elevated authorization and audit records.

## Migrations and seed data

SQL migrations live in backend/migrations and are applied in filename order by backend/app/bootstrap.py. Each applied migration is recorded in schema_migrations with a SHA-256 checksum; changing an already-applied migration causes startup/bootstrap to stop rather than silently diverge. Migration 001 creates the initial application schema, transaction coordinator journal and append-only custody event table. Migration 002 backfills the legacy custody_events rows without duplicating matching events.

The bootstrap runner creates/ensures the configured administrator identity on all three nodes and checks that its numeric account ID is consistent across them. A mismatch stops bootstrap and requires explicit reconciliation. This is not yet a general account provisioning or cross-node identity synchronization workflow.

Seed data is fictional, deterministic where practical, and clearly marked as demonstration data. Re-running seed commands must not duplicate records. Tests use isolated test databases or transaction-safe fixtures and must never wipe production data.

## Custody history

Evidence registration appends a registered event to evidence_custody_events. A transfer locks the evidence row, reads the latest handler, and appends a new transfer event. Events are not updated or deleted by the API. The case detail and global evidence directory expose the current chain state. Database-level enforcement against direct privileged SQL edits remains a hardening task.

## Case registry and fragmentation verification

Each city has a separate case_registry table, distinct from the fragmented cases table. It records the case UUID, case number and authoritative owner city. Migration 007 backfills it from existing cases. Case creation and the fictional seed process write the case row and registry row in the same local transaction. The registry deliberately has no cascading foreign key to cases: deleting a case row leaves a detectable registry entry.

The verification endpoint compares the union of case fragments with the union of registry entries, checks that every case is stored on its declared city, checks disjointness, and checks that people, evidence, notes, assignments and custody events have local parents. It detects missing case fragments while their registry entry survives. The registry is co-located with the owner city, so loss of the entire city database or simultaneous loss of both records still requires independent backup evidence.
