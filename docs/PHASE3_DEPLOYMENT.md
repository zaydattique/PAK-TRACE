# Phase 3 | VPS release and final acceptance

## Release state

PAK-TRACE is implemented on the existing draft PR #1, branch `implementation/core`. The latest inspected head was `a7798a32aaa5474fcc967c610a27a82fb66f5e07`; GitHub Actions run #335 passed on that head. Before deployment, fetch the latest PR head and require a successful CI run for that exact SHA. Deploy no moving branch and no commit whose CI result is stale.

Target host: shared Ubuntu 24.04.4 VPS `threezero-main`. Public hostname: `paktrace.loop3zero.site`, a dedicated subdomain under Loop3zero. The operator confirmed the DNS A record resolves to `104.207.92.140`. Do not change the apex domain, Loop3zero website, existing virtual hosts or unrelated DNS records.

## Verified preflight and backup state

Read-only checks on 2026-12-26 observed:

- Nginx active and `nginx -t` successful.
- PostgreSQL 16 clusters `paktrace1`, `paktrace2`, `paktrace3` online on loopback ports 5541, 5542 and 5543.
- The separate host PostgreSQL main cluster on 5432 was online and must remain untouched.
- All three PAK-TRACE clusters reported `wal_level=logical`, `max_prepared_transactions=20`, `max_replication_slots=5` and `max_wal_senders=5`.
- The `paktrace` database existed on all three nodes and was approximately 7.5 MB on each.
- Ports 18510 and 18511 were free; `/opt/paktrace` and `/etc/paktrace` were absent.
- Root filesystem had 1.9 GB free (92% used); RAM was 1.9 GiB with about 973 MiB available; swap had about 619 MiB free.

The operator created custom-format backups at `/var/backups/paktrace/lahore.dump`, `karachi.dump` and `islamabad.dump`. `pg_restore -l` successfully read all three archives. Keep these files unchanged through deployment and verify disk headroom again before installing dependencies.

The old manually created smoke-test objects are known: Lahore has `paktrace.paktrace_demo_pub` publication and `paktrace.replication_demo` table; Karachi has `paktrace_demo_sub` subscription and the replicated table; Islamabad has no such table. The one test row is fictional. These are not the application's production replication topology.

## Hard safety boundaries

- Use only PostgreSQL clusters on ports 5541, 5542 and 5543.
- Never modify, restart, or connect PAK-TRACE setup scripts to the host's primary PostgreSQL cluster on 5432.
- Keep all database listeners loopback-only.
- Use a dedicated `paktrace` Unix account, `/opt/paktrace` application tree and `/etc/paktrace` secrets.
- Never edit existing Nginx site files, stop unrelated services, kill broad process groups, upgrade global packages, or clean unrelated disk contents.
- Keep bootstrap administrator URLs and replication credentials out of the runtime environment.
- Do not seed fictional records into the deployed instance unless explicitly required for a verified presentation scenario. The application must start with the actual application schema and an administrator account, not a pre-filled sample dataset.
- Keep PR #1 open and draft until live acceptance is complete.

## Step 1: recheck capacity and boundaries

Run the read-only `scripts/vps-preflight.sh` after cloning, or run equivalent read-only host checks before cloning. Confirm Nginx is valid, all three city clusters are healthy, 5432 remains the separate main cluster, 18510 is free, and the dedicated application/config paths do not already exist.

Because the host has limited disk and memory headroom, do not run parallel builds or install unnecessary packages. Use the committed Python requirements and npm lockfile. Do not upgrade system Python, Node.js, npm, PostgreSQL or Nginx.

## Step 2: create secrets locally

Create `/etc/paktrace/bootstrap.env` from `.env.example` and `/etc/paktrace/paktrace.env` from `deploy/paktrace-runtime.env.example`. Generate unique strong secrets locally. Bootstrap settings must map exactly to the three local `paktrace` databases on ports 5541, 5542 and 5543.

The runtime file contains only:
- `SECRET_KEY`
- `CORS_ORIGINS=https://paktrace.loop3zero.site`
- `DATABASE_URL_LAHORE`, `DATABASE_URL_KARACHI`, `DATABASE_URL_ISLAMABAD`
- `DATABASE_MONITOR_URL_LAHORE`, `DATABASE_MONITOR_URL_KARACHI`, `DATABASE_MONITOR_URL_ISLAMABAD`

The temporary bootstrap file additionally contains the three `DATABASE_ADMIN_URL_*` values, `PAKTRACE_REPLICATION_PASSWORD`, `DEFAULT_ADMIN_EMAIL` and `DEFAULT_ADMIN_PASSWORD`. Restrict it to the deployment account and remove it after successful provisioning and a separately verified recovery copy. Never paste secrets into chat or commit them.

## Step 3: deploy the exact tested application

Fetch the current PR #1 head and verify its exact SHA has a successful CI run. Do not deploy based only on the older Phase 2 SHA or a branch name.

Create the dedicated service account and directories without overwriting an existing path. Check out the verified commit into `/opt/paktrace/app`. Create `/opt/paktrace/shared` with ownership restricted to the service account.

Run `scripts/bootstrap.sh` as the service account with `PAKTRACE_BOOTSTRAP_ENV_FILE=/etc/paktrace/bootstrap.env`. This provisions restricted application and monitoring logins, applies migrations 001–007, creates the admin account, configures FDW and configures the final reference-catalog publication/subscriptions. Bootstrap must not change PostgreSQL cluster configuration or restart PostgreSQL.

Build the frontend from the committed lockfile with `scripts/build-frontend.sh`. If disk space becomes insufficient, stop; do not delete unrelated files or backups to make room.

## Step 4: verify production replication, then retire the old smoke test

Before removing the legacy objects, verify that Lahore has publication `paktrace_reference_pub`, Karachi has enabled subscription `paktrace_reference_karachi`, Islamabad has enabled subscription `paktrace_reference_islamabad`, and both subscriber workers are running. Compare the full `public.reference_catalog` contents on all three nodes and confirm the expected reference rows are present.

Only after that verification:
1. Drop `paktrace_demo_sub` on Karachi so its old publisher slot can be released.
2. Drop `paktrace_demo_pub` on Lahore.
3. Drop only `paktrace.replication_demo` on Lahore and Karachi.
4. Confirm the new production subscriptions and reference rows remain healthy.

Do not drop the `paktrace` schema, any database, any role used by the application, or any PostgreSQL cluster. Islamabad has no legacy table to remove. Keep the pre-bootstrap backups until the complete live acceptance suite passes.

## Step 5: install isolated services

Install `deploy/paktrace-api.service` as `/etc/systemd/system/paktrace-api.service`, with `/etc/paktrace/paktrace.env`. The API must listen only on `127.0.0.1:18510`.

Copy `deploy/nginx-paktrace.conf` to a new `/etc/nginx/sites-available/paktrace` file. It is configured for `paktrace.loop3zero.site`. Enable only this new site. Run `nginx -t` before reloading Nginx. Obtain HTTPS using the host's established certificate process. Do not change the Loop3zero apex site or existing virtual hosts.

## Step 6: final acceptance

Capture timestamp, deployed SHA and evidence for:
- HTTPS frontend and API health; API process and listener are loopback-only.
- Administrator sign-in, investigator/reviewer permissions, account management and logout.
- Case creation/search/status, people, evidence, custody transfers, assignments, notes and audit.
- Three independent city databases and live health/degraded-node handling.
- FDW cross-city queries with source attribution and partial results.
- Production reference-catalog replication publisher, both subscribers, worker state and data convergence.
- Fragmentation ownership, disjointness, completeness and derived-parent integrity.
- MVCC/row-lock behaviour and 2PC commit, rollback and in-doubt recovery.
- Logs contain no credentials or real personal data.
- Core workflows on at least two independent devices.
- Baseline and post-deployment checks for all five unrelated websites.

Do not claim a check passed without captured evidence from this deployment.

## Rollback

For an application failure, stop only `paktrace-api.service`, restore the previous PAK-TRACE application release and matching runtime file, then restart only that unit and verify health. Do not delete databases or reverse migrations by dropping tables. Database restoration is a separate, explicitly approved recovery operation using the verified backups.

## Current deployment boundary

The repository and PR can be updated and CI can be checked through GitHub. This ChatGPT session has no SSH/shell execution channel, so it cannot create VPS files, run migrations, configure systemd/Nginx, or issue certificates directly. The VPS has not yet received the application deployment. Do not represent the application as live until the operator has run the release steps and captured the acceptance evidence above.
