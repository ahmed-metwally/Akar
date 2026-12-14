#!/usr/bin/env bash
# يطبّق الهجرات بالترتيب ثم يتحقق أن RLS نافذ.
# يفشل إن وُجدت مشكلة واحدة: التغطية المعلنة على منظومة غير نافذة أسوأ من لا تغطية.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || { echo "لا يوجد .env — انسخ .env.example إليه أولاً"; exit 1; }
set -a; . ./.env; set +a

: "${DB_PORT:=5433}"; : "${DB_HOST:=localhost}"; : "${DB_NAME:=akar}"
: "${APP_DB_USER:=akar_app}"
: "${SERVICE_DB_PASSWORD:?set SERVICE_DB_PASSWORD in .env}"
export PGPASSWORD="$POSTGRES_PASSWORD"
PSQL="psql -h $DB_HOST -p $DB_PORT -U postgres -d $DB_NAME -v ON_ERROR_STOP=1 -q"

echo "في انتظار قاعدة البيانات…"
for i in $(seq 1 30); do
  psql -h "$DB_HOST" -p "$DB_PORT" -U postgres -d "$DB_NAME" -c 'select 1' >/dev/null 2>&1 && break
  [ "$i" = 30 ] && { echo "القاعدة لم تستجب. هل docker compose up شغّال؟"; exit 1; }
  sleep 2
done

# ── ترتيب التطبيق مكتوبٌ هنا، لا مُستنتَجاً من glob على مجلد واحد ──
# سلسلة المنصة: ما يسبق الخدمات ويُشترك فيه — الجداول القائمة في public، وRLS،
# ودور التطبيق، والفاحص. ثم سلسلةُ كل خدمة على حدة (`PRODUCT-SPEC.md` §ت-2).
PLATFORM_SERIES=(
  db/migrations/0001_init.sql
  db/migrations/0002_rls.sql
  db/migrations/0003_schema_gaps.sql
  db/migrations/0004_app_role.sql
  db/migrations/0005_document_retention.sql
  db/migrations/0006_service_boundary_check.sql
)

# الحدود التسع (MELK-0014). وحداتُ النشر قد تكون أقل، والمخططات تسعةٌ بلا نقصان
# (MELK-0022): `catalog` و`listings` وحدةُ نشرٍ واحدة بمخططين منفصلين.
SERVICE_SERIES=(
  identity
  verification
  catalog
  listings
  payments
  messaging
  discovery
  moderation
  analytics
)

for f in "${PLATFORM_SERIES[@]}"; do
  [ -f "$f" ] || { echo "هجرةٌ مذكورةٌ في الترتيب وغير موجودة: $f"; exit 1; }
  echo "── $(basename "$f")"
  $PSQL -f "$f"
done

for svc in "${SERVICE_SERIES[@]}"; do
  dir="db/$svc/migrations"
  [ -d "$dir" ] || { echo "خدمةٌ مذكورةٌ في الترتيب بلا مجلد هجرات: $dir"; exit 1; }
  # الترتيب داخل السلسلة بالبادئة الرقمية — وهذا معنى «سلسلة»
  shopt -s nullglob
  files=("$dir"/[0-9]*.sql)
  shopt -u nullglob
  [ ${#files[@]} -gt 0 ] || { echo "سلسلةُ $svc فارغة: $dir"; exit 1; }
  for f in "${files[@]}"; do
    echo "── $svc/$(basename "$f")"
    $PSQL -f "$f"
  done
done

# كلمة مرور دور التطبيق تُضبط من .env، لا من ملف هجرة في git
$PSQL -c "alter role ${APP_DB_USER} with password '${APP_DB_PASSWORD}';"

# وكذلك أدوارُ الخدمات. كلمةٌ واحدة للتطوير المحلي؛ وفي الإنتاج لكل دورٍ سرُّه
# من مدير الأسرار، وإلا كان فصلُ الأدوار اسماً بلا أثر.
for svc in "${SERVICE_SERIES[@]}"; do
  $PSQL -c "alter role akar_${svc} with password '${SERVICE_DB_PASSWORD}';"
done

echo
echo "── التحقق أن RLS نافذ"
problems=$($PSQL -tAc "select count(*) from rls_enforcement_problems();")
if [ "$problems" != "0" ]; then
  echo "فشل: $problems مشكلة"
  $PSQL -c "select * from rls_enforcement_problems();"
  exit 1
fi
echo "نافذ: صفر مشاكل."
