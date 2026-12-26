#!/usr/bin/env bash
# Read-only VPS preflight for PAK-TRACE. No packages, services, files or databases are changed.
set -u
section(){ printf '\n========== %s ==========\n' "$1"; }
section "HOST"
date -Is
hostnamectl --static 2>/dev/null || hostname
. /etc/os-release 2>/dev/null && printf 'OS=%s %s\n' "${NAME:-unknown}" "${VERSION_ID:-unknown}"
uname -m
section "CAPACITY"
df -h /
free -h
section "POSTGRESQL CLUSTERS"
if command -v pg_lsclusters >/dev/null 2>&1; then pg_lsclusters; else echo "pg_lsclusters unavailable"; fi
section "PAK-TRACE SERVICES"
for unit in postgresql@16-paktrace1.service postgresql@16-paktrace2.service postgresql@16-paktrace3.service paktrace-api.service nginx.service; do
  printf '%-42s' "$unit"
  systemctl is-active "$unit" 2>/dev/null || true
done
section "LISTENERS"
ss -lntp 2>/dev/null | awk 'NR==1 || /:80[[:space:]]|:443[[:space:]]|:5432[[:space:]]|:5541[[:space:]]|:5542[[:space:]]|:5543[[:space:]]|:18510[[:space:]]|:18511[[:space:]]/'
section "NGINX CONFIGURATION"
if command -v nginx >/dev/null 2>&1; then nginx -t 2>&1; else echo "nginx unavailable"; fi
section "PAK-TRACE PATHS"
for path in /opt/paktrace /etc/paktrace /etc/systemd/system/paktrace-api.service /etc/nginx/sites-available/paktrace; do
  if [ -e "$path" ]; then ls -ld "$path"; else printf 'ABSENT %s\n' "$path"; fi
done
section "END"
echo "Read-only preflight complete. No changes were made."
