# Operations and VPS Deployment

## Host and service boundaries

The presentation host is the shared Ubuntu 24.04.4 VPS `threezero-main`. It serves five unrelated production websites, including Loop3zero. Treat every unrelated service, directory, database and Nginx configuration as production-critical.

PAK-TRACE uses only its three dedicated PostgreSQL 16 clusters:

| Service | City | Port |
|---|---|---:|
| paktrace1 | Lahore | 5541 |
| paktrace2 | Karachi | 5542 |
| paktrace3 | Islamabad | 5543 |

The host's primary PostgreSQL 16 cluster on port 5432 is unrelated and must never be modified, restarted or used by PAK-TRACE. All PAK-TRACE database listeners must remain loopback-only.

## Observed host state (2026-12-26)

- Nginx was active and `nginx -t` passed.
- The three PAK-TRACE PostgreSQL clusters were online; all three databases are named `paktrace`.
- All three clusters reported PostgreSQL 16, `wal_level=logical`, `max_prepared_transactions=20`, `max_replication_slots=5` and `max_wal_senders=5`.
- The three database sizes were approximately 7.5 MB each; each cluster data directory was 47 MB.
- Ports 18510 and 18511 were free at the last listener check.
- `/opt/paktrace` and `/etc/paktrace` did not exist at the last check.
- Root filesystem had 1.9 GB free (92% used). RAM was 1.9 GiB with about 973 MiB available and swap had about 619 MiB free. Recheck immediately before deployment; do not run unrelated cleanup or global upgrades.

The host facts above are observations, not permanent guarantees. Re-run the read-only preflight before every deployment.

## Legacy replication smoke-test residue

Before application bootstrap, Lahore and Karachi contained a manually created `paktrace.replication_demo` table. Lahore had publication `paktrace_demo_pub`; Karachi had subscription `paktrace_demo_sub`. One fictional verification row had replicated from Lahore to Karachi. Islamabad did not contain that table. These objects are not part of the application schema or final replication topology.

Pre-bootstrap custom-format backups were created at:

- `/var/backups/paktrace/lahore.dump`
- `/var/backups/paktrace/karachi.dump`
- `/var/backups/paktrace/islamabad.dump`

All three archives were successfully read by `pg_restore -l`. These are local pre-bootstrap recovery files, not off-host backups.

Do not remove the old smoke-test objects until the production reference-catalog publication and both subscriber workers have been configured and verified. Then, and only then, remove the old subscription on Karachi, the old publication on Lahore, and the exact `paktrace.replication_demo` table on Lahore and Karachi. Do not drop the `paktrace` schema, any database, or any PostgreSQL cluster. Keep the three backup archives until post-deployment verification is complete.

## Deployment identity and paths

Public hostname: `paktrace.loop3zero.site`  
DNS A record observed by the operator: `104.207.92.140`

Use a dedicated unprivileged Unix account and these paths:

- `/opt/paktrace/app`: checked-out application source
- `/opt/paktrace/app/.venv`: Python virtual environment (created by `scripts/bootstrap.sh`)
- `/opt/paktrace/shared`: runtime-owned files
- `/etc/paktrace/bootstrap.env`: temporary bootstrap-only credentials
- `/etc/paktrace/paktrace.env`: runtime-only credentials
- `/etc/systemd/system/paktrace-api.service`: API unit
- `/etc/nginx/sites-available/paktrace`: dedicated Nginx site

The systemd unit uses `/opt/paktrace/app/.venv`. Do not use the old `/opt/paktrace/venv` path mentioned in earlier notes.

## Environment and database provisioning

Set the three `DATABASE_URL_*` values to the dedicated `paktrace_app` login, using ports 5541, 5542 and 5543. Set the three `DATABASE_MONITOR_URL_*` values to `paktrace_monitor` on the matching city port. Set each `DATABASE_ADMIN_URL_*` to a protected PostgreSQL administrative connection for its matching local cluster. Set `PAKTRACE_REPLICATION_PASSWORD` to a unique random value of at least 20 characters and set a strong initial `DEFAULT_ADMIN_PASSWORD`.

Create bootstrap and runtime environment files directly on the VPS with restrictive permissions. Never commit, print, or send secret values in chat.

Run `scripts/bootstrap.sh` from the repository root as the dedicated service account with `PAKTRACE_BOOTSTRAP_ENV_FILE=/etc/paktrace/bootstrap.env`. It creates `.venv`, installs the pinned backend requirements, provisions restricted logins, applies checksum-verified migrations, configures FDW, and configures the Lahore reference-catalog publication with Karachi and Islamabad subscribers. It does not change PostgreSQL configuration or restart clusters.

Build the frontend separately from `frontend/` using the committed lockfile: `npm ci` followed by `npm run build`, or run `scripts/build-frontend.sh` from the repository root. Do not use an unpinned `npm install` for deployment.

The runtime file at `/etc/paktrace/paktrace.env` must contain only `SECRET_KEY`, `CORS_ORIGINS`, the three application database URLs and the three monitoring database URLs. Keep admin URLs, replication password and initial admin password out of the runtime file. The API does not need bootstrap administrator credentials after provisioning.

## Services and reverse proxy

Install `deploy/paktrace-api.service` as `/etc/systemd/system/paktrace-api.service`. It binds Uvicorn only to `127.0.0.1:18510`.

Copy `deploy/nginx-paktrace.conf` to a new `/etc/nginx/sites-available/paktrace` file. It is configured for `paktrace.loop3zero.site`. Enable only this new site; do not edit the default site or any existing virtual host. Run `nginx -t` before reloading Nginx. Configure HTTPS using the host's established certificate process after DNS resolution is confirmed. Never expose ports 5541-5543 or 18510 publicly.

## Safe operations and rollback

Operate only on `paktrace-api.service` and the dedicated PAK-TRACE Nginx site. Do not use broad process kills, global package upgrades, destructive disk cleanup, or commands that affect the primary PostgreSQL cluster or unrelated websites.

Keep the previous application release and verified database backups intact. A failed application release should stop only `paktrace-api.service`, restore the previous PAK-TRACE application release and matching runtime file, then restart only that unit and recheck health. Schema rollback is a separate recovery operation; never reverse a migration by dropping application data.

Stopping PAK-TRACE must not stop PostgreSQL clusters by default. Teardown must never delete databases or cluster directories unless the operator explicitly requests that separate destructive operation.

## Live acceptance checks

Record timestamp, exact deployed commit and output for each check:

- API active and listening only on loopback; frontend and API health over HTTPS.
- Admin, investigator and reviewer permissions; logout and session handling.
- Case, person, evidence, custody transfer, assignment, notes and audit workflows.
- All three city databases, FDW source attribution and partial-node behaviour.
- Reference-catalog publication/subscriber convergence and worker state.
- Fragmentation ownership, disjointness, completeness and derived-parent checks.
- MVCC/row-lock behaviour and 2PC commit, rollback and in-doubt recovery.
- No secrets or real personal data in logs.
- Core workflows on at least two independent devices.
- Baseline and post-deployment health checks for all five unrelated websites.

Do not mark a check passed without evidence from that exact deployment. The application is not production-ready until these live acceptance checks are complete.
