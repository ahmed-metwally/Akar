#!/usr/bin/env bash
# Runs one service's development server.
# Usage: ./services/run-service.sh identity [port]
# Assumes db/apply.sh has run, so the schema and the service role exist.
set -euo pipefail
cd "$(dirname "$0")/.."
[ -f .env ] || { echo "no .env at repository root"; exit 1; }
set -a; . ./.env; set +a
service="${1:?service name required, e.g. identity}"
port="${2:-8001}"
export PYTHONPATH="$PWD/services:$PWD/services/$service"
exec python "services/$service/manage.py" runserver "127.0.0.1:$port"
