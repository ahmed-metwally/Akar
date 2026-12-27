#!/usr/bin/env python3
"""فحصُ المخطط النهائي بعد `0006` — إزالةُ العدّاد.

**ويُشغَّل بعد `db/apply.sh` لا قبله.** نجاحُ ما لا يمسّ قاعدةً **لا يُثبت أن
الهجرة طُبِّقت ولا أن المخطط خالٍ من بقايا العدّاد** — وهذا الملفُّ هو ما
يُثبته أو ينفيه.

**وبـ`psycopg2` لا بـ`psql`**: النسخةُ الأولى كانت صدَفةً تنادي `psql`،
و`psql` **ليس في `PATH` على جهاز التطوير** — فسقط الفحصُ لسببٍ لا علاقةَ له
بما يفحصه. وطقمُ الاختبارات كلُّه يتصل بـ`psycopg2`، فهذا يتبعه.
"""

import os
import sys

import psycopg2

ok = fail = 0


def chk(name, expected, got):
    global ok, fail
    if expected == got:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} — توقّعتُ [{expected}] ووجدتُ [{got}]")


def conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


def one(c, sql, params=None):
    # **ولا تُمرَّر `params` فارغة**: psycopg2 يُفسّر `%` مُعامِلاً متى وُجدت
    # وسائط — و`like 'meter\\_%'` فيه `%` حرفيّ، فيسقط بـ`IndexError`.
    if params:
        c.execute(sql, params)
    else:
        c.execute(sql)
    row = c.fetchone()
    return row[0] if row else None


db = conn()
db.autocommit = True
with db.cursor() as c:
    print("=== ١ · الأعمدةُ السبعة ===")
    cols = one(c, """
        select coalesce(string_agg(column_name, ',' order by column_name), '')
          from information_schema.columns
         where table_schema = 'verification'
           and table_name   = 'ownership_evidence'
           and (column_name like 'meter\\_%' or column_name like 'name\\_match\\_%')
    """)
    chk("لا عمودَ عدّادٍ باقٍ", "", cols)

    print("=== ٢ · المعاجمُ الثلاثة ===")
    types = one(c, """
        select coalesce(string_agg(t.typname, ',' order by t.typname), '')
          from pg_type t join pg_namespace n on n.oid = t.typnamespace
         where n.nspname = 'verification'
           and t.typname in ('meter_kind', 'meter_relation', 'name_match_result')
    """)
    chk("لا معجمَ عدّادٍ باقٍ", "", types)

    print("=== ٣ · القيودُ التي تذكر العدّاد ===")
    cons = one(c, """
        select coalesce(string_agg(c.conname, ',' order by c.conname), '')
          from pg_constraint c
          join pg_class r on r.oid = c.conrelid
          join pg_namespace n on n.oid = r.relnamespace
         where n.nspname = 'verification'
           and pg_get_constraintdef(c.oid) ilike '%meter%'
    """)
    chk("لا قيدَ يذكر العدّاد", "", cons)

    print("=== ٤ · المناظيرُ والدوالُّ ===")
    views = one(c, """
        select coalesce(string_agg(table_name, ',' order by table_name), '')
          from information_schema.views
         where table_schema = 'verification' and view_definition ilike '%meter%'
    """)
    chk("لا view يذكر العدّاد", "", views)
    # **و`pg_get_functiondef` لا تُستعمل هنا**: تسقط على الدوالِّ التجميعية
    # (`"array_agg" is an aggregate function`)، **وترتيبُ تقييم الشروط غيرُ
    # مضمون** فقد تُقيَّم قبل ترشيح المخطط. و`prosrc` جسمُ الدالّة نفسُه،
    # و`prokind='f'` يُخرج التجميعيةَ والنافذية.
    fns = one(c, """
        select coalesce(string_agg(p.proname, ',' order by p.proname), '')
          from pg_proc p join pg_namespace n on n.oid = p.pronamespace
         where n.nspname = 'verification'
           and p.prokind = 'f'
           and p.prosrc ilike '%meter%'
    """)
    chk("لا دالّةَ تذكر العدّاد", "", fns)

    print("=== ٥ · سلامةُ مسار الإثبات بعد الحذف ===")
    # **الحذفُ لم يأخذ معه ما لا يخصّه**: أعمدةُ القرار باقيةٌ بأسمائها.
    keep = one(c, """
        select coalesce(string_agg(column_name, ',' order by column_name), '')
          from information_schema.columns
         where table_schema = 'verification' and table_name = 'ownership_evidence'
           and column_name in ('primary_doc_kind', 'status', 'reviewer_rule_note',
                               'rejection_note', 'reviewed_by', 'reviewed_at',
                               'projected_at')
    """)
    chk("أعمدةُ القرار السبعة باقية",
        "primary_doc_kind,projected_at,rejection_note,reviewed_at,"
        "reviewed_by,reviewer_rule_note,status", keep)

    chk("دالّةُ القرار قائمة", 1, one(c, """
        select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
         where n.nspname = 'verification' and p.proname = 'decide_evidence'
    """))
    chk("و`update` ما زال مسحوباً عن دور الخدمة", False, one(c, """
        select has_table_privilege('akar_verification',
                                   'verification.ownership_evidence', 'update')
    """))
    chk("وRLS مُفعَّلٌ ومفروضٌ على الجدول", True, one(c, """
        select c.relrowsecurity and c.relforcerowsecurity
          from pg_class c join pg_namespace n on n.oid = c.relnamespace
         where n.nspname = 'verification' and c.relname = 'ownership_evidence'
    """))
    pol = one(c, """
        select count(*) from pg_policies
         where schemaname = 'verification' and tablename = 'ownership_evidence'
    """)
    print(f"  (عددُ سياسات الجدول: {pol} — رقمٌ يُقرأ، ولا يُحكَم به هنا)")

    print("=== ٦ · هل وصلت القاعدةُ إلى `0006` أصلاً؟ ===")
    # **وهذا هو السؤالُ الحاكم**: قاعدةٌ لم تُطبَّق عليها `0006` تُظهر الأعمدةَ
    # كلَّها، فيكون الفشلُ أعلاه **فشلَ تطبيقٍ لا فشلَ حذف**.
    present = one(c, """
        select count(*) from information_schema.columns
         where table_schema = 'verification' and table_name = 'ownership_evidence'
           and column_name = 'meter_relation'
    """)
    if present:
        print("  ⚠ `meter_relation` موجود — **`0006` لم تُطبَّق**، فما أعلاه ليس حكماً على الحذف")
    else:
        print("  `0006` مُطبَّقة.")

print()
print("─" * 40)
print(f"  نجح: {ok}   ·   فشل: {fail}")
sys.exit(1 if fail else 0)
