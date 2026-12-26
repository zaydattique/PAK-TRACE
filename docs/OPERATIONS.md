# Operations and VPS Deployment

## Current presentation host

Host label: `threezero-main`  
Operating system: Ubuntu 24.04.4 LTS  
Architecture: x86_64  
Node.js: v20.20.2  
npm: 10.8.2  
Python: 3.12.3  
Git: 2.43.0

The host is shared with five existing production websites and their application services. Treat every unrelated service, directory, database and Nginx configuration as production-critical.

## Existing PAK-TRACE database services

| Service | Port | Current purpose |
|---|---:|---|
| paktrace1 | 5541 | Lahore PostgreSQL 16 node |
| paktrace2 | 5542 | Karachi PostgreSQL 16 node |
| paktrace3 | 5543 | Islamabad PostgreSQL 16 node |

The clusters were created independently and started. Each has a `paktrace` database. Logical replication from Node 1 to Node 2 was smoke-tested using the `replication_demo` table. A replicated row was observed on Node 2 and the subscription worker was online at the time of verification. Recheck before every presentation; this is a historical observation, not a permanent health guarantee.

The existing PostgreSQL main cluster on port 5432 belongs to the host environment and is not a PAK-TRACE database. Do not modify it.

## Known application ports at initial audit

Ports 18510 and 18511 were free during the last read-only runtime check. They are candidate ports only, not an installed service contract. Before deployment, recheck listeners and select dedicated loopback-only ports. Never assume a port remains free.

## Deployment rules

1. Fetch the current repository main branch before deployment.
2. Clone the repository into a dedicated path such as `/opt/paktrace`. Do not clone over an existing directory.
3. Create a dedicated unprivileged service account and application-owned directories.
4. Keep secrets in a root-readable environment file outside the Git checkout.
5. Install backend dependencies in a project virtual environment.
6. Build the frontend and serve the static output through a dedicated Nginx site configuration.
7. Run FastAPI under a dedicated systemd unit bound to loopback.
8. Keep PostgreSQL ports bound to loopback. Never expose 5541-5543 publicly.
9. Validate the new Nginx configuration before reload. Add a separate site file; do not edit existing production site files.
10. Verify application health, database health, logs and all existing website health checks after deployment.

Docker is not installed on the current VPS. The VPS uses the already provisioned PostgreSQL clusters. Docker Compose may be used for local development on a machine where Docker is supported, but it is not a prerequisite for this host deployment.

## Expected repository deployment layout

The final implementation must document the exact paths it actually uses. Proposed layout:

- `/opt/paktrace/app`: checked-out application source
- `/opt/paktrace/venv`: Python virtual environment
- `/opt/paktrace/shared`: runtime-owned files that must not be committed
- `/etc/paktrace/paktrace.env`: secrets and environment configuration
- `/etc/systemd/system/paktrace-api.service`: API service
- `/etc/nginx/sites-available/paktrace`: dedicated Nginx site
- `/etc/nginx/sites-enabled/paktrace`: enabled site link

Paths must be reconciled with the final implementation before being treated as live facts.

## Database role and distributed topology setup

Set the three DATABASE_URL_* values to the dedicated paktrace_app login and the three DATABASE_MONITOR_URL_* values to the paktrace_monitor login. Set each DATABASE_ADMIN_URL_* to a protected PostgreSQL administrative connection for its matching local cluster. Set PAKTRACE_REPLICATION_PASSWORD to a unique random value of at least 20 characters. Set DEFAULT_ADMIN_PASSWORD to a strong initial administrator password.

Copy .env.example to /etc/paktrace/bootstrap.env and fill the bootstrap credentials. Make the file readable only by the deployment service account that runs bootstrap (for example chown paktrace:paktrace /etc/paktrace/bootstrap.env && chmod 600). Run scripts/bootstrap.sh from the repository root as that service account with PAKTRACE_BOOTSTRAP_ENV_FILE=/etc/paktrace/bootstrap.env. Remove the bootstrap file after provisioning and migration are complete.

The systemd service reads /etc/paktrace/paktrace.env. Create this as a separate runtime file from deploy/paktrace-runtime.env.example, containing SECRET_KEY, CORS_ORIGINS, the three DATABASE_URL_* application URLs, and the three DATABASE_MONITOR_URL_* monitoring URLs. Do not put DATABASE_ADMIN_URL_*, PAKTRACE_REPLICATION_PASSWORD or DEFAULT_ADMIN_PASSWORD in the runtime file. The API uses the monitoring login for replication/prepared-transaction catalog inspection; it does not need administrative credentials at runtime. Do not leave a bootstrap .env file in the application checkout.

Bootstrap provisions restricted application and monitoring logins, applies checksum-verified migrations, configures postgres_fdw schemas/global views, and configures the Lahore reference-catalog publication with Karachi and Islamabad subscribers. Bootstrap requires PostgreSQL 16 with wal_level=logical, at least two replication slots and WAL senders on Lahore, and max_prepared_transactions greater than zero on every node. It does not modify postgresql.conf or restart clusters automatically. If a setting is wrong, stop and schedule a controlled PostgreSQL configuration change separately.

The application logins are provisioned without SUPERUSER, CREATEDB, CREATEROLE, REPLICATION or BYPASSRLS. They cannot update/delete audit or custody history; only the temporary concurrency probe table has DELETE permission. Monitoring logins are non-superuser members of pg_monitor with SELECT only on reference_catalog and distributed_records. Migration 007 creates and backfills the separate per-city case registry used by fragmentation completeness checks. The dedicated replication login is created on Lahore by bootstrap and receives SELECT on reference_catalog only.

## Fictional demonstration data

After the versioned migrations and administrator bootstrap have completed, fictional classroom records can be inserted on all three nodes with:

```bash
PAKTRACE_SEED_DEMO=YES python backend/app/seed_demo.py
```

The explicit environment flag is required. The seed uses stable UUIDs and fixed case/evidence references so rerunning it is idempotent. It must only be run against the PAK-TRACE demonstration databases. It does not create real-world records.

## Operator commands

The implementation phase must add and test a single command interface, preferably `scripts/paktrace`, with these subcommands:

```bash
sudo /opt/paktrace/app/scripts/paktrace status
sudo /opt/paktrace/app/scripts/paktrace start
sudo /opt/paktrace/app/scripts/paktrace stop
sudo /opt/paktrace/app/scripts/paktrace restart
sudo /opt/paktrace/app/scripts/paktrace logs
sudo /opt/paktrace/app/scripts/paktrace verify
sudo /opt/paktrace/app/scripts/paktrace update
```

These commands are a required interface specification. Do not copy them as working commands until the script exists and its behaviour is documented. The final implementation must define safe ordering, privilege requirements, rollback behaviour and exit codes.

Useful read-only checks during deployment:

```bash
sudo systemctl --no-pager --type=service --state=running
sudo nginx -t
sudo ss -lntp
df -h /
free -h
pg_lsclusters
```

## Update and rollback

Updates must fetch the intended commit, preserve the environment file and runtime data, run migrations with a documented backup/recovery strategy, build assets, restart only PAK-TRACE services and perform health checks. Do not use destructive cleanup commands, broad process kills, global package upgrades or changes to shared Nginx configuration. A failed update must leave a known previous release available for rollback.

## Stop and teardown

Stopping PAK-TRACE must stop only its API service and any PAK-TRACE-owned frontend process. It must not stop PostgreSQL clusters that may be required for a presentation or another PAK-TRACE component unless the operator explicitly requests database shutdown. Teardown is a separate documented operation and must never delete databases or cluster directories by default.

## Live verification

Before presenting:
- confirm all three PostgreSQL clusters are online
- confirm the API and frontend respond over HTTPS
- confirm login and core case/evidence workflows
- confirm FDW queries identify all available source nodes
- confirm replication state from PostgreSQL catalogs
- run fragmentation and reconstruction checks
- run the concurrency and prepared-transaction recovery demonstration
- test from at least two independent devices
- check the five unrelated production websites before and after deployment

Do not claim a check passed unless its output was captured for that run.