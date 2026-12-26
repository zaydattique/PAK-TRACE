#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
ENV_FILE="${PAKTRACE_BOOTSTRAP_ENV_FILE:-/etc/paktrace/bootstrap.env}"
[[ -f "$ENV_FILE" ]] || { echo "Missing bootstrap environment file: $ENV_FILE"; exit 1; }
set -a
. "$ENV_FILE"
set +a
python3 -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
pip install -r backend/requirements.txt
python scripts/provision-db-roles.py
python backend/app/bootstrap.py
