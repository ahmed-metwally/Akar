# ═══ اختيارُ عميل psql: من الجهاز إن وُجد، وإلا من داخل الحاوية ═══
#
# يُستدعى بـ`. "$(dirname "$0")/_psql_client.sh"` ثم `psql_for <اسم القاعدة>`،
# وهي تطبع أمرَ العميل كاملاً. والمصدرُ واحدٌ لـ`apply.sh` و`dev.sh` معاً:
# كانت نسختان، فأُصلحت إحداهما وبقيت الأخرى تفشل بنفس السبب (تذكرة 250).
#
# **وعلى جهاز صاحب المستودع لا PostgreSQL مثبَّتٌ أصلاً** — لا مجلدَ له تحت
# `Program Files`، والقاعدةُ تعمل في docker. فكان `apply.sh` يقول «القاعدة لم
# تستجب» والقاعدةُ تستجيب، و`dev.sh` يقول «ثبّت عميل PostgreSQL» والعميلُ
# موجودٌ داخل الحاوية. **والبحثُ في `Program Files` وحدَه لا يكفي**: يُصلح جهازَ
# من ثبّت العميل ويترك من يعتمد على الحاوية — وهو الحالُ الافتراضيُّ لأن
# `.env.example` يختار المنفذ 5433 **تجنُّباً لتعارضٍ مع Postgres مثبَّت**.
#
# **ويُكشف بالتجربة لا بالاستجواب**: `docker ps | grep` قال «لا حاويةَ أصلاً»
# وهي Up منذ ساعة. جُرِّد CR وفُرِّقت الحالات فبقي يكذب — ولكلِّ استجوابٍ
# طبقاتُ فشلٍ لا تُحصى (تنسيقُ الإخراج · سياقُ docker · صَدَفةٌ ترى الأمرَ
# وأخرى لا)، **والتجربةُ تتخطّاها جميعاً**: «أينجح؟» لا «أتبدو ناجحة؟».
#
# **والجسُّ على `postgres` لا على قاعدة المشروع**: هذه قد لا تكون أُنشئت بعد،
# و`dev.sh` يُسقطها عمداً — فجسٌّ عليها يفشل حيث كلُّ شيءٍ سليم.
#
# **والمنفذُ داخل الحاوية 5432 لا `DB_PORT`**: ذاك منفذُ المضيف المُسنَد إليه.
_PSQL_MODE=""
_psql_resolve() {
  [ -n "$_PSQL_MODE" ] && return 0
  if command -v psql >/dev/null 2>&1; then
    _PSQL_MODE="host"; return 0
  fi
  local probe="docker exec -i -e PGPASSWORD=$PGPASSWORD"
  probe="$probe -e PGCLIENTENCODING=${PGCLIENTENCODING:-UTF8} ${DB_CONTAINER:-akar-db}"
  probe="$probe psql -h 127.0.0.1 -p 5432 -U $MIGRATION_DB_USER -d postgres -q"
  if $probe -c 'select 1' >/dev/null 2>&1; then
    echo "psql غير مثبَّتٍ على الجهاز — أستعمل العميلَ داخل ${DB_CONTAINER:-akar-db}." >&2
    _PSQL_MODE="docker"; return 0
  fi
  {
    echo "لا psql على الجهاز، ونداءُ العميل داخل ${DB_CONTAINER:-akar-db} فشل:"
    echo
    $probe -c 'select 1' 2>&1 | sed 's/^/    /' | head -8
    echo
    echo "  إن كانت الحاويةُ واقفة:   docker compose up -d db"
    echo "  وإن كانت تعمل فالخطأُ أعلاه هو السبب — لا تخميناً مني."
    echo "  أو ثبّت عميلَ PostgreSQL وضعه على PATH."
  } >&2
  exit 1
}
psql_for() {
  _psql_resolve
  if [ "$_PSQL_MODE" = "host" ]; then
    echo "psql -h $DB_HOST -p $DB_PORT -U $MIGRATION_DB_USER -d $1 -v ON_ERROR_STOP=1 -q"
  else
    echo "docker exec -i -e PGPASSWORD=$PGPASSWORD -e PGCLIENTENCODING=${PGCLIENTENCODING:-UTF8}" \
         "${DB_CONTAINER:-akar-db} psql -h 127.0.0.1 -p 5432 -U $MIGRATION_DB_USER -d $1" \
         "-v ON_ERROR_STOP=1 -q"
  fi
}
