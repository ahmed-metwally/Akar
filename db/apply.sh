#!/usr/bin/env bash
# يطبّق الهجرات بالترتيب ثم يتحقق أن RLS نافذ.
# يفشل إن وُجدت مشكلة واحدة: التغطية المعلنة على منظومة غير نافذة أسوأ من لا تغطية.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || { echo "لا يوجد .env — انسخ .env.example إليه أولاً"; exit 1; }
set -a; . ./.env; set +a

: "${DB_PORT:=5433}"; : "${DB_HOST:=localhost}"; : "${DB_NAME:=akar}"
: "${APP_DB_USER:=akar_app}"
export PGPASSWORD="$POSTGRES_PASSWORD"
PSQL="psql -h $DB_HOST -p $DB_PORT -U postgres -d $DB_NAME -v ON_ERROR_STOP=1 -q"

echo "في انتظار قاعدة البيانات…"
for i in $(seq 1 30); do
  psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c 'select 1' >/dev/null 2>&1 && break
  [ "$i" = 30 ] && { echo "القاعدة لم تستجب. هل docker compose up شغّال؟"; exit 1; }
  sleep 2
done

for f in db/migrations/*.sql; do
  echo "── $(basename "$f")"
  $PSQL -f "$f"
done

# كلمة مرور دور التطبيق تُضبط من .env، لا من ملف هجرة في git
$PSQL -c "alter role ${APP_DB_USER} with password '${APP_DB_PASSWORD}';"

echo
echo "── التحقق أن RLS نافذ"
problems=$($PSQL -tAc "select count(*) from rls_enforcement_problems();")
if [ "$problems" != "0" ]; then
  echo "فشل: $problems مشكلة"
  $PSQL -c "select * from rls_enforcement_problems();"
  exit 1
fi
echo "نافذ: صفر مشاكل."
