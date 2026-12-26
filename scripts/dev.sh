#!/usr/bin/env bash
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
. .venv/bin/activate
exec uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 18510 --reload
