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
# وسرُّه كذلك: `POSTGRES_PASSWORD` اسمٌ موروث من العنقود المحلي، ويبقى الافتراض
export PGPASSWORD="${MIGRATION_DB_PASSWORD:-$POSTGRES_PASSWORD}"
# **وترميزُ العميل صريحٌ لا متروكٌ للطرفية**: `psql` على وِندوز يأخذه من
# صفحةِ ترميز الكونسول (WIN1252)، وملفاتُ الهجرة **عربيةٌ بترميز UTF-8** —
# فيقرأ بايتاتِ UTF-8 على أنها WIN1252 ويموت بـ«no equivalent in encoding
# UTF8» في أول تعليقٍ عربيّ. **والسلسلةُ كلُّها معلَّقةٌ بالعربية، فهذا سطرُ
# تشغيلٍ لا تحسين.**
export PGCLIENTENCODING="${PGCLIENTENCODING:-UTF8}"
# دورُ الهجرات قابلٌ للضبط: على عنقودٍ محلي هو `postgres`، وعلى خدمةٍ مُدارة
# (RDS · Cloud SQL · Azure) هو الدورُ المفوَّض الذي تُعطيك إياه الخدمة — و`postgres`
# هناك إمّا غيرُ موجود أو دورُ المزوّد. و`0007` يسجّل مَن طبّق فعلاً، فيستثنيه الفاحص.
: "${MIGRATION_DB_USER:=postgres}"
# ومصدرُ اختيار العميل واحدٌ مع `dev.sh` — انظر تعليلَه هناك.
. "$(dirname "$0")/_psql_client.sh"
PSQL="$(psql_for "$DB_NAME")"

echo "في انتظار قاعدة البيانات…"
for i in $(seq 1 30); do
  # **بنفس العميل المختار أعلاه**: انتظارٌ بـ`psql` مجرَّدٍ يفشل دائماً حيث
  # لا عميلَ على الجهاز، فيُعلَن موتُ قاعدةٍ حيّة.
  $PSQL -c 'select 1' >/dev/null 2>&1 && break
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
  # **قبل سلاسل الخدمات بقصد**، ورقمُه أكبر من `0007` الذي يجري بعدها: سياساتُ
  # `verification` تقوم على `app_is_reviewer()`، فلا بدّ أن توجد قبل جداولها.
  # والترتيبُ هو هذه المصفوفات لا أسماءُ الملفات.
  db/migrations/0009_named_reviewer.sql
)

# وما يجري **بعد** سلاسل الخدمات: هجرةٌ عابرةٌ تمسّ أدوارها، وهي تُنشأ في سلاسلها.
# ولولا الفصلُ لمرّت حلقتُه على `akar_app` وحده، فتبقى أدوارُ الخدمات التسعة بلا
# `execute` على دوالّ الهوية — ولا يفشل التطبيق، بل **ترجع صفوفُها فارغةً بعد
# النشر**، لأن تعبير كل سياسةٍ ينديها بصلاحية الدور المستعلِم. والفرعُ (ر) في
# الفاحص يحرس هذا الترتيب، فإعادتُه إلى موضعه الأول تُحمِّر البوابة بدل أن تمرّ
# صامتة.
POST_SERVICE_SERIES=(
  db/migrations/0007_function_privileges.sql
  # وبعده بقصد: §3 فيه يجعل كلَّ دالّةٍ تُولد مغلقةً لـPUBLIC، ودالّةُ قراءة القيم
  # تُنشأ بعده لترث ذلك بدل أن تُولد مفتوحة (#90).
  db/migrations/0008_tunable_values.sql
  # وبعده بقصد كذلك: يبذر قيمةً في `catalog.setting` الذي يُنشئه 0008 (#34).
  db/migrations/0010_building_match_radius.sql

  # وبعده بقصد كذلك: يبذر قيمةً في `analytics.setting` الذي يُنشئه 0008
  # (MELK-0051).
  db/migrations/0011_visit_session_gap.sql

  # وبعدها: Outbox وسجلُّ الإبطال في المخططات التسعة (#38 · MELK-0048). ورقمُها
  # 0012 لأن 0011 نزل main بـMELK-0051 ولا يُنقَل مدموج، و0010 متروكٌ لـ#34.
  db/migrations/0012_outbox_and_consumed.sql

  # و0013 محجوزٌ لـ#162.
  #
  # وبعدها: قيمُ حدِّ معدّل التسجيل (#65) — `identity.setting` يُنشَأ في 0008.
  #
  # **وكانت 0012 فاصطدمت.** دُمج #241 و#193 كلٌّ على حدة، فنزل `main` ملفّان
  # بالرقم نفسِه: `0012_outbox_and_consumed` و`0012_registration_limit_settings`.
  # **ولم يفشل شيء** — هذه السلسلةُ تُقرأ من هذه المصفوفة لا بالبادئة، فكلاهما
  # جرى. والعطبُ في القراءة لا في التطبيق: من أحال إلى «الهجرة 0012» وجد اثنتين،
  # ومن رتّب بالبادئة يوماً لم يعرف أيَّهما أولاً.
  #
  # **وانتقل الأحدثُ فتحاً للرقم** (`AGENTS.md` البند ٣): #193 نزل `main` أولاً،
  # و#241 بعده. فهذا الملفُّ صار 0014 — و0013 محجوزٌ لـ#162 فلا يُؤخذ.
  #
  # **ودمجُ التعليقين شابك كلَّ واحدٍ بملفِّ الآخر** وقتَ الدمج: تعليقُ #38 وقع
  # فوق ملفِّ التسجيل، وتعليقُ «0013 محجوز» فوق ملفِّ Outbox. أُعيد كلٌّ إلى موضعه.
  db/migrations/0014_registration_limit_settings.sql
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

# ولا مجلدَ خدمةٍ خارج الترتيب المكتوب، ولا ملفَ هجرةٍ بلا بادئةٍ رقمية داخله:
# كلاهما لا يُطبَّق، ومخططُه لا يُنشأ — والبوابةُ تقول «صفر مشاكل» لأنها لا ترى ما
# لم يُخلق. والفحصُ **قبل** تطبيق أي شيء: فشلٌ بعده يترك قاعدةً نصفَ مطبَّقة، وهي
# غيرُ قابلةٍ لإعادة التطبيق.
for dir in db/*/migrations; do
  svc="${dir#db/}"; svc="${svc%/migrations}"
  listed=no
  for s in "${SERVICE_SERIES[@]}"; do [ "$s" = "$svc" ] && listed=yes; done
  [ "$listed" = yes ] || { echo "مجلدُ هجراتٍ خارج الترتيب المكتوب: $dir"; exit 1; }
  shopt -s nullglob
  stray=()
  for f in "$dir"/*.sql; do
    case "$(basename "$f")" in [0-9]*) ;; *) stray+=("$f");; esac
  done
  shopt -u nullglob
  [ ${#stray[@]} -eq 0 ] || {
    echo "ملفُ هجرةٍ بلا بادئةٍ رقمية لا يُطبَّق: ${stray[*]}"; exit 1; }
done

for f in "${PLATFORM_SERIES[@]}"; do
  [ -f "$f" ] || { echo "هجرةٌ مذكورةٌ في الترتيب وغير موجودة: $f"; exit 1; }
  echo "── $(basename "$f")"
  # **`< "$f"` لا `-f "$f"`**: مع الحاوية يكون المسارُ على المضيف فلا تجده.
  # والاسمُ مطبوعٌ قبلها، فلا يضيع موضعُ الخطأ.
  $PSQL < "$f"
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
    # **`< "$f"` لا `-f "$f"`**: مع الحاوية يكون المسارُ على المضيف فلا تجده.
  # والاسمُ مطبوعٌ قبلها، فلا يضيع موضعُ الخطأ.
  $PSQL < "$f"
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
  # **`< "$f"` لا `-f "$f"`**: مع الحاوية يكون المسارُ على المضيف فلا تجده.
  # والاسمُ مطبوعٌ قبلها، فلا يضيع موضعُ الخطأ.
  $PSQL < "$f"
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
