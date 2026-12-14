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
# ودور التطبيق، والفاحص. ثم سلسلةُ كل خدمة على حدة (`.scratch/00-product-spec/spec.md` §ت-2).
PLATFORM_SERIES=(
  db/migrations/0001_init.sql
  db/migrations/0002_rls.sql
  db/migrations/0003_schema_gaps.sql
  db/migrations/0004_app_role.sql
  db/migrations/0005_document_retention.sql
  db/migrations/0006_service_boundary_check.sql
)

# وما يجري **بعد** سلاسل الخدمات: هجرةٌ عابرةٌ تمسّ أدوارها، وهي تُنشأ في سلاسلها.
# ولولا الفصلُ لمرّت حلقتُه على `akar_app` وحده، فتبقى أدوارُ الخدمات التسعة بلا
# `execute` على دوالّ الهوية — ولا يفشل التطبيق، بل **ترجع صفوفُها فارغةً بعد
# النشر**، لأن تعبير كل سياسةٍ ينديها بصلاحية الدور المستعلِم. والفرعُ (ر) في
# الفاحص يحرس هذا الترتيب، فإعادتُه إلى موضعه الأول تُحمِّر البوابة بدل أن تمرّ
# صامتة.
POST_SERVICE_SERIES=(
  db/migrations/0007_function_privileges.sql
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

# ولا مجلدَ خدمةٍ خارج الترتيب: مجلدٌ يُضاف تحت `db/` ولا يُذكر هنا لا يُطبَّق،
# ومخططُه لا يُنشأ — والبوابةُ تقول «صفر مشاكل» لأنها لا ترى ما لم يُخلق.
for dir in db/*/migrations; do
  svc="${dir#db/}"; svc="${svc%/migrations}"
  listed=no
  for s in "${SERVICE_SERIES[@]}"; do [ "$s" = "$svc" ] && listed=yes; done
  [ "$listed" = yes ] || { echo "مجلدُ هجراتٍ خارج الترتيب المكتوب: $dir"; exit 1; }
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

# كلمات المرور تُضبط من .env، لا من ملف هجرة في git. وتُمرَّر متغيّرَ psql
# (`:'pw'`) لا نصاً مُقحماً في SQL: سرٌّ فيه فاصلةٌ عليا يكسر الأمر، وسرٌّ مُعادٍ
# ينفّذ ما شاء **بدور المالك** — جرّبناه، فصار الدورُ superuser والفاحصُ يرجع صفراً.
# وعبر stdin لا `-c`: psql لا يفسّر متغيّراته في `-c` أصلاً، ويمرّرها نصاً للخادم.
$PSQL -v role="${APP_DB_USER}" -v pw="${APP_DB_PASSWORD}" <<'SQL'
alter role :"role" with password :'pw';
SQL

for svc in "${SERVICE_SERIES[@]}"; do
  $PSQL -v role="akar_${svc}" -v pw="${SERVICE_DB_PASSWORD}" <<'SQL'
alter role :"role" with password :'pw';
SQL
done

for f in "${POST_SERVICE_SERIES[@]}"; do
  [ -f "$f" ] || { echo "هجرةٌ مذكورةٌ في الترتيب وغير موجودة: $f"; exit 1; }
  echo "── $(basename "$f")"
  $PSQL -f "$f"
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
