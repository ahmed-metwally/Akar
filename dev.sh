#!/usr/bin/env bash
# One command for a clean run: a fresh database, every migration, every test.
# It finds its own tools, so a newly opened terminal needs no setup at all.
#
#   ./dev.sh          reset + apply + test   (the usual one)
#   ./dev.sh apply    reset + apply only
#   ./dev.sh test     test only, against the database as it stands
#
# Why this exists: the test suite leaves rows behind by design — every run
# starts from an empty database so a broken migration shows up at once instead
# of hiding behind accumulated state. Running the tests twice without a reset
# therefore fails on a unique constraint, which looks like a defect and is not.
set -euo pipefail
cd "$(dirname "$0")"

[ -f .env ] || { echo "لا يوجد .env في جذر المستودع — انسخ .env.example إليه أولاً"; exit 1; }
set -a; . ./.env; set +a

# The migrations carry Arabic comments in UTF-8. psql on Windows otherwise reads
# them in the console codepage and stops at the first one it cannot map.
export PGCLIENTENCODING=UTF8

# Without the :? form, `set -u` kills the script with "POSTGRES_PASSWORD:
# unbound variable" — a message about bash, not about what is missing. The
# default only needs it when MIGRATION_DB_PASSWORD is absent.
export PGPASSWORD="${MIGRATION_DB_PASSWORD:-${POSTGRES_PASSWORD:?غير معرَّف في .env — انسخه من .env.example واضبط قيمته}}"

# The tests print their names in Arabic. Python on Windows picks the console
# codepage for stdout, which is cp1252 the moment the output goes anywhere but
# a terminal — a pipe, a redirect, a tool capturing the run — and the first
# Arabic line then dies on UnicodeEncodeError. The run is fine; only the
# printing is not. Pinning the encoding keeps a piped run identical to a
# terminal one.
export PYTHONIOENCODING=utf-8

# The PostgreSQL installer on Windows rarely puts psql on PATH, and asking each
# developer to edit their shell profile is a step that gets forgotten.
if ! command -v psql >/dev/null 2>&1; then
  for bin in "/c/Program Files/PostgreSQL"/*/bin "/c/Program Files (x86)/PostgreSQL"/*/bin; do
    [ -x "$bin/psql.exe" ] && PATH="$PATH:$bin"
  done
  export PATH
fi
# **ولا يُفشَل هنا إن لم يوجد**: كان يقول «ثبّت عميل PostgreSQL» والعميلُ
# موجودٌ داخل الحاوية — فيُرسَل القارئُ إلى تثبيتٍ لا يحتاجه. ومن لا تثبيتَ
# عنده ولا حاويةً تعمل يراه من `_psql_client.sh` برسالةٍ تذكر الطريقين.

# Same reason: a terminal opened outside the virtualenv has no Django.
if [ -z "${VIRTUAL_ENV:-}" ]; then
  for activate in venv/Scripts/activate venv/bin/activate; do
    # shellcheck disable=SC1090
    [ -f "$activate" ] && { . "$activate"; break; }
  done
fi

: "${DB_HOST:=localhost}"; : "${DB_PORT:=5433}"; : "${DB_NAME:=akar}"
: "${MIGRATION_DB_USER:=postgres}"

# A database that is simply not running is the most common first failure, and
# psql's own message does not mention the container that should be serving it.
# ومصدرُ اختيار العميل واحدٌ مع `apply.sh` — تعليلُه في `db/_psql_client.sh`.
export PGPASSWORD="${PGPASSWORD:-${MIGRATION_DB_PASSWORD:-${POSTGRES_PASSWORD:-}}}"
. ./db/_psql_client.sh
PSQL_ADMIN="$(psql_for postgres)"

$PSQL_ADMIN -c "select 1" >/dev/null 2>&1 || {
  echo "لا اتصال بقاعدة البيانات على $DB_HOST:$DB_PORT — شغّلها أولاً:"
  echo "    docker compose up -d"
  exit 1; }

reset_db() {
  echo "── قاعدة نظيفة"
  $PSQL_ADMIN \
    -c "drop database if exists $DB_NAME with (force);" \
    -c "create database $DB_NAME;"
}

case "${1:-all}" in
  all)   reset_db; ./db/apply.sh; ./services/run-tests.sh ;;
  apply) reset_db; ./db/apply.sh ;;
  test)  ./services/run-tests.sh ;;
  *)     echo "الاستعمال: ./dev.sh [all|apply|test]"; exit 2 ;;
esac
