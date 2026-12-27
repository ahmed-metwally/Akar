#!/usr/bin/env bash
# check_meter_removed.sh — فحصُ المخطط النهائي بعد `0006`
#
# **ويُشغَّل بعد `db/apply.sh` لا قبله.** نجاحُ الاختبارات التي لا تمسّ قاعدةً
# **لا يُثبت أن الهجرة طُبِّقت ولا أن المخطط خالٍ من بقايا العدّاد** — وهذا
# الملفُّ هو ما يُثبته أو ينفيه.
set -u
cd "$(dirname "$0")/.."
[ -f .env ] && set -a && . ./.env && set +a
DB_HOST="${DB_HOST:-localhost}"; DB_PORT="${DB_PORT:-5433}"
DB_NAME="${DB_NAME:-akar}"; U="${MIGRATION_DB_USER:-postgres}"
export PGPASSWORD="${MIGRATION_DB_PASSWORD:-${POSTGRES_PASSWORD:-}}"
Q="psql -h $DB_HOST -p $DB_PORT -U $U -d $DB_NAME -tA -v ON_ERROR_STOP=1"

ok=0; fail=0
chk() { # اسم  القيمةُ المتوقَّعة  الناتج
  if [ "$2" = "$3" ]; then ok=$((ok+1)); echo "  PASS  $1";
  else fail=$((fail+1)); echo "  FAIL  $1 — توقّعتُ [$2] ووجدتُ [$3]"; fi
}

echo "=== ١ · الأعمدةُ السبعة ==="
cols=$($Q -c "select coalesce(string_agg(column_name, ',' order by column_name), '')
  from information_schema.columns
  where table_schema='verification' and table_name='ownership_evidence'
    and (column_name like 'meter\_%' or column_name like 'name\_match\_%')") || exit 1
chk "لا عمودَ عدّادٍ باقٍ" "" "$cols"

echo "=== ٢ · المعاجمُ الثلاثة ==="
types=$($Q -c "select coalesce(string_agg(t.typname, ',' order by t.typname), '')
  from pg_type t join pg_namespace n on n.oid = t.typnamespace
  where n.nspname='verification'
    and t.typname in ('meter_kind','meter_relation','name_match_result')")
chk "لا معجمَ عدّادٍ باقٍ" "" "$types"

echo "=== ٣ · القيودُ التي تذكر العدّاد ==="
cons=$($Q -c "select coalesce(string_agg(conname, ',' order by conname), '')
  from pg_constraint c
  join pg_class r on r.oid = c.conrelid
  join pg_namespace n on n.oid = r.relnamespace
  where n.nspname='verification' and pg_get_constraintdef(c.oid) ilike '%meter%'")
chk "لا قيدَ يذكر العدّاد" "" "$cons"

echo "=== ٤ · Views ودوالُّ تذكر العدّاد ==="
views=$($Q -c "select coalesce(string_agg(table_name, ',' order by table_name), '')
  from information_schema.views where table_schema='verification'
    and view_definition ilike '%meter%'")
chk "لا view يذكر العدّاد" "" "$views"
fns=$($Q -c "select coalesce(string_agg(p.proname, ',' order by p.proname), '')
  from pg_proc p join pg_namespace n on n.oid = p.pronamespace
  where n.nspname='verification' and pg_get_functiondef(p.oid) ilike '%meter%'")
chk "لا دالّةَ تذكر العدّاد" "" "$fns"

echo "=== ٥ · سلامةُ مسار الإثبات بعد الحذف ==="
# **الأعمدةُ التي يقوم عليها القرارُ باقية**، فالحذفُ لم يأخذ معه ما لا يخصّه.
keep=$($Q -c "select coalesce(string_agg(column_name, ',' order by column_name), '')
  from information_schema.columns
  where table_schema='verification' and table_name='ownership_evidence'
    and column_name in ('primary_doc_kind','status','reviewer_rule_note',
                        'rejection_note','reviewed_by','reviewed_at','projected_at')")
chk "أعمدةُ القرار السبعة باقية" \
  "primary_doc_kind,projected_at,rejection_note,reviewed_at,reviewed_by,reviewer_rule_note,status" "$keep"
fn=$($Q -c "select count(*) from pg_proc p join pg_namespace n on n.oid=p.pronamespace
  where n.nspname='verification' and p.proname='decide_evidence'")
chk "دالّةُ القرار قائمة" "1" "$fn"
upd=$($Q -c "select has_table_privilege('akar_verification',
  'verification.ownership_evidence','update')")
chk "و\`update\` ما زال مسحوباً عن دور الخدمة" "f" "$upd"
pol=$($Q -c "select count(*) from pg_policies
  where schemaname='verification' and tablename='ownership_evidence'")
rls=$($Q -c "select relrowsecurity and relforcerowsecurity from pg_class c
  join pg_namespace n on n.oid=c.relnamespace
  where n.nspname='verification' and c.relname='ownership_evidence'")
chk "وRLS مُفعَّلٌ ومفروضٌ على الجدول" "t" "$rls"
echo "  (عددُ سياسات الجدول: $pol — رقمٌ يُقرأ، ولا يُحكَم به هنا)"

echo
echo "────────────────────────────────"
echo "  نجح: $ok   ·   فشل: $fail"
[ "$fail" -eq 0 ] || exit 1
