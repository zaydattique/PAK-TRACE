# Phase 3 | VPS release and presentation

## Current state

Phase 2 is complete and its CI passed on commit `55c5d0c3dda156ef36042525b1e09cd9a9324f08`. Phase 3 is now active. This document is the release runbook; it does not claim a live deployment.

Target host: existing shared Ubuntu 24.04 VPS `threezero-main`. Public hostname: `paktrace.loop3zero.site`, a dedicated subdomain under the existing Loop3zero domain. It also serves five unrelated production websites, including Loop3zero. PAK-TRACE must be isolated and must not modify those sites or the host's primary PostgreSQL cluster.

## Hard deployment boundaries

- Use a dedicated `paktrace` Unix account, `/opt/paktrace` application tree and `/etc/paktrace` secrets.
- Use the existing PAK-TRACE PostgreSQL 16 clusters only: ports 5541, 5542 and 5543. Keep them loopback-only.
- Never modify or restart PostgreSQL on port 5432.
- Never run global package upgrades, broad process kills, disk cleanup, or edits to unrelated Nginx sites.
- Do not change PostgreSQL configuration automatically. If replication slots, WAL senders, `wal_level`, or prepared-transaction settings are insufficient, stop and plan a controlled change.
- Keep PR #1 open and draft until live release checks pass. Deploy the exact tested commit, not an unreviewed moving branch.
- Keep bootstrap-only administrator URLs and replication credentials out of the API runtime environment. Delete the temporary bootstrap environment only after successful provisioning and a separately verified recovery backup.
- Do not put passwords or secret values in shell history, GitHub, logs, screenshots or chat.

## Step 1: read-only VPS preflight

Before cloning, run this read-only command from PowerShell or a terminal:

```bash
ssh root@104.207.92.140 "hostname; date -Is; df -h /; free -h; pg_lsclusters; systemctl is-active nginx; nginx -t; ss -lntp | grep -E ':(80|443|5432|5541|5542|5543|18510|18511)\\b' || true; for u in postgresql@16-paktrace1 postgresql@16-paktrace2 postgresql@16-paktrace3 paktrace-api; do systemctl is-active \$u 2>/dev/null || true; done; ls -ld /opt/paktrace /etc/paktrace 2>/dev/null || true"
```

After the repository is cloned, the full read-only `scripts/vps-preflight.sh` can be run with `sudo bash /opt/paktrace/app/scripts/vps-preflight.sh`. It reports the same host resources, cluster state, relevant listeners, Nginx syntax and PAK-TRACE paths/services. It does not install, write, restart or stop anything.

Review the complete output before continuing. Stop if disk headroom is insufficient, a candidate port is occupied, a PAK-TRACE cluster is unhealthy, or Nginx is already invalid. Do not try to fix unrelated host problems as part of this deployment.

## Step 2: deployment inputs

The selected hostname is `paktrace.loop3zero.site`. Create a dedicated DNS A record for this subdomain pointing to the VPS address `104.207.92.140`; do not change the apex `loop3zero.site` record or any existing Loop3zero DNS records. Check for an existing A/AAAA/CNAME record first and resolve any conflict before changing DNS. HTTPS issuance requires the subdomain to resolve to this VPS; do not expose the application on an unencrypted public port.

Generate secrets locally with a password manager or a cryptographically secure generator. Prepare:
- A runtime environment file based on `deploy/paktrace-runtime.env.example`.
- A temporary bootstrap file based on `.env.example`, containing the three local PostgreSQL administrator URLs, application and monitor URLs, a unique replication password and a strong initial administrator password.
- A verified backup/recovery plan for all three PAK-TRACE databases before applying or changing schema.

Never send these files or secret values through chat. Create them directly on the VPS with restrictive permissions.

## Step 3: clone and provision

Use a clean dedicated path. Do not overwrite an existing `/opt/paktrace`. Fetch the exact Phase 2 tested commit `55c5d0c3dda156ef36042525b1e09cd9a9324f08` from the existing PR branch after confirming it is still the approved release head. Inspect the working tree and commit before running bootstrap.

Create the `paktrace` service account and owned directories. Build the Python virtual environment and frontend from the committed lockfile. Run `scripts/provision-db-roles.py` and `backend/app/bootstrap.py` through the documented bootstrap script only after confirming the three database URLs map to ports 5541/5542/5543 and the three database names are exactly `paktrace`.

Bootstrap requires:
- PostgreSQL 16 and all three PAK-TRACE clusters online.
- Lahore logical replication prerequisites and sufficient slots/senders.
- `max_prepared_transactions > 0` on every city cluster.
- An independently verified backup.
- A strong initial admin password and unique replication secret.

Bootstrap does not rewrite PostgreSQL configuration or restart clusters. Stop if prerequisites are not satisfied.

## Step 4: private API and separate Nginx site

Install `deploy/paktrace-api.service` as `/etc/systemd/system/paktrace-api.service`, with the runtime-only file at `/etc/paktrace/paktrace.env`. Confirm the API binds only to `127.0.0.1:18510`.

Copy `deploy/nginx-paktrace.conf` to a new `/etc/nginx/sites-available/paktrace` file and replace its example hostname with `paktrace.loop3zero.site`. Enable only this new site. Do not edit the default site or any existing virtual host. Run `nginx -t` before reload. Configure HTTPS using the host's established certificate process after DNS is verified.

## Step 5: live verification

Capture the timestamp, exact commit SHA and command output for each check:
- systemd API active and loopback-only listener.
- HTTPS frontend and API health.
- administrator sign-in, investigator/reviewer permissions and logout.
- create/search case, person, evidence and custody transfer using fictional data.
- all three city DBs, FDW source attribution and partial-node handling.
- replication publisher/subscriber convergence and worker state.
- fragmentation/reconstruction and derived-parent integrity.
- MVCC/row-lock and 2PC commit, rollback and in-doubt recovery.
- logs contain no secrets or real personal data.
- at least two independent devices complete core workflows.
- all five unrelated websites pass their baseline checks before and after deployment.

Do not mark any check passed without captured evidence from this deployment.

## Step 6: rollback

Keep the previous application release intact. On a failed application release, stop only `paktrace-api.service`, restore the previous PAK-TRACE release and its matching runtime config, then restart only that unit and recheck health. Do not roll back schema migrations by deleting data or dropping tables. Database restore is a separate operator-approved recovery procedure using the verified backups.

## Current blocker

No remote SSH/shell execution channel is connected to this ChatGPT session. Therefore no command has been run on the VPS and no live deployment is claimed. The operator must run the read-only preflight first. The public hostname is also not yet confirmed.

## Presentation deliverables after live verification

Generate the report, slides, viva guide, screenshot guide and reproducible test record only from the actual deployed build and captured evidence. Never fabricate screenshots, results or performance claims.
