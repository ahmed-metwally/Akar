#!/usr/bin/env bash
# psql على قاعدة المشروع، بكلِّ ما يلزمه مضبوطاً.
#
#   ./db/psql.sh -c "select 1"
#   ./db/psql.sh -f db/analytics/migrations/0002_visit.sql
#   ./db/psql.sh                      # جلسةٌ تفاعلية
#
# **لماذا غلافٌ لا سطرٌ يُكتب في كل مرة**: نداءُ psql باليد سقط ثلاثَ مراتٍ في
# يومين، في ثلاثةِ مواضعَ مختلفة — **ولا واحدةٌ منها في SQL**:
#
#   · الترميز   — `0x8f in encoding WIN1252`: التعليقاتُ عربيةٌ وpsql يقرأ صفحةَ
#                 ترميز الكونسول. و`apply.sh` يضبطه، والنداءُ اليدويُّ لا يرثه.
#   · كلمةُ المرور — psql يسألها فيسقط في أمرٍ غيرِ تفاعليّ.
#   · المسار     — مثبِّتُ PostgreSQL على وِندوز نادراً ما يضع psql على PATH،
#                 فطرفٌ جديدٌ لا يجده. و`dev.sh` يبحث عنه، وهذا يبحث بنفس الطريقة.
#
# **وكلُّ واحدةٍ منها تُنتج رسالةً تتحدّث عن الأداة لا عن العمل** — فيُفتَّش في
# المكان الخطأ. فجُمعت هنا مرةً واحدة.
set -uo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || { echo "لا يوجد .env في جذر المستودع"; exit 1; }
set -a; . ./.env; set +a

export PGCLIENTENCODING=UTF8
export PGPASSWORD="${MIGRATION_DB_PASSWORD:-${POSTGRES_PASSWORD:?غير معرَّف في .env}}"

if ! command -v psql >/dev/null 2>&1; then
  for bin in "/c/Program Files/PostgreSQL"/*/bin "/c/Program Files (x86)/PostgreSQL"/*/bin; do
    [ -x "$bin/psql.exe" ] && PATH="$PATH:$bin"
  done
  export PATH
fi
command -v psql >/dev/null 2>&1 || {
  echo "psql غير موجود — ثبّت عميل PostgreSQL، أو شغّله داخل الحاوية:"
  echo "    docker exec -i akar-db psql -U postgres -d ${DB_NAME:-akar}"
  exit 1; }

exec psql \
  -h "${DB_HOST:-localhost}" -p "${DB_PORT:-5433}" \
  -U "${MIGRATION_DB_USER:-postgres}" -d "${DB_NAME:-akar}" \
  -v ON_ERROR_STOP=1 "$@"
