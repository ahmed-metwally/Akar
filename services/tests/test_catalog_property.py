"""ترحيل `catalog`: العقار في مخططه، والبحث المكاني يعمل بعده كما كان.

المرجع: `.scratch/07-schema-per-service/issues/03-migrate-catalog-schema.md` ·
`SYSTEM.md` §3 (`catalog` يملك المكان) · MELK-0022 (الحدّ بالصلاحيات لا بالاتفاق).

الاختبارُ على قاعدةٍ حقيقية بدورٍ غير مالك: PostGIS وRLS لا وجودَ لهما في
قاعدةٍ موهومة (ADR-0005)، والفهرسُ المكاني لا يُثبَت عملُه إلا بخطة تنفيذٍ
حقيقية.
"""
import os
import psycopg2

DENIED = "42501"   # insufficient_privilege

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _connect(user, password, options=None):
    kw = {}
    if options:
        kw["options"] = options
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
        **kw,
    )


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


def ex(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)


print("\n=== 1. العقار في مخطط catalog ===")

check(
    "property في مخطط catalog",
    q("""select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
         where c.relname = 'property' and n.nspname = 'catalog'""") != [],
)
check(
    "ولم يبقَ منه أثرٌ في public",
    q("""select 1 from pg_class c join pg_namespace n on n.oid = c.relnamespace
         where c.relname = 'property' and n.nspname = 'public'""") == [],
)

print("\n=== 2. دورُ catalog يعمل على الجدول في مخططه ===")

# الجدولُ انتقل بـ ACL مالكه القديم (`akar_app` دورُ المونوليث)، ولا تمسّ
# الصلاحيةُ الافتراضية جدولاً قائماً — فبغير منحٍ صريح يصير الجدولُ في مخطط
# الخدمة وخدمتُه لا تراه.
svc = _connect("akar_catalog", os.environ.get("SERVICE_DB_PASSWORD", ""),
               options="-c search_path=pg_catalog")
svc.autocommit = True


def svc_try(sql, params=None):
    """ينفّذ بدور الخدمة ويرجع (نجح, رمز الخطأ)."""
    try:
        with svc.cursor() as c:
            c.execute(sql, params)
        return True, None
    except psycopg2.Error as exc:
        return False, exc.pgcode


def svc_q(sql, params=None):
    """يستعلم بدور الخدمة؛ None حين تُرفض الصلاحية."""
    try:
        with svc.cursor() as c:
            c.execute(sql, params)
            return c.fetchall()
    except psycopg2.Error as exc:
        return exc


done, code = svc_try("select count(*) from catalog.property")
check("يقرأ جدولَه", done, code or "")
done, code = svc_try("delete from catalog.property where false")
check("ولا يحذف منه", not done and code == DENIED, code or "نجح الحذف")

print("\n=== 3. السياسةُ الثالثة: عقارٌ عليه إعلانٌ منشور مرئيٌّ للخدمة ===")

# بياناتُ الحالة: مالكٌ وعقارٌ لا إعلانَ عليه، ثم إعلانٌ منشورٌ عليه.
# المستعلِمُ دورُ الخدمة بلا هوية — فالفرعان الأولان (المالكُ والإدارة) ساقطان،
# ولا يبقى إلا الثالث. وهو بالضبط ما تحتاجه #105.
# معرّفاتٌ ثابتة و`on conflict do nothing` كنمط بقية الأطقم: الجولةُ الثانية
# بلا تصفيرٍ لا تفشل على قيدِ تفرُّد.
OWNER = "29000000-0000-4000-8000-000000000001"
HIDDEN = "29000000-0000-4000-8000-000000000002"   # عقارٌ بلا إعلانٍ منشور
SHOWN = "29000000-0000-4000-8000-000000000003"    # عقارٌ عليه إعلانٌ منشور

ex("""insert into app_user (id, phone, display_name, is_admin, is_blocked)
     values (%s, '+201000000029', 'مالكُ اختبارِ الترحيل', false, false)
     on conflict (id) do nothing""", (OWNER,))
ex("""insert into catalog.property
       (id, owner_id, type, city, area_size, area_unit, location)
     values
       (%s, %s, 'apartment'::public.property_type, 'أبوكبير', 120, 'sqm',
        public.st_setsrid(public.st_makepoint(31.66, 30.72), 4326)::public.geography),
       (%s, %s, 'apartment'::public.property_type, 'أبوكبير', 130, 'sqm',
        public.st_setsrid(public.st_makepoint(31.67, 30.73), 4326)::public.geography)
     on conflict (id) do nothing""", (HIDDEN, OWNER, SHOWN, OWNER))
ex("""insert into listing (id, property_id, owner_id, purpose, price, status, published_at)
     values (%s, %s, %s, 'sale'::public.listing_purpose, 1000000,
             'published'::public.listing_status, now())
     on conflict (id) do nothing""",
  ("29000000-0000-4000-8000-000000000004", SHOWN, OWNER))

hidden_id, shown_id = HIDDEN, SHOWN

visible = svc_q("select id from catalog.property where id = any(%s::uuid[])",
                ([hidden_id, shown_id],))
seen = [] if isinstance(visible, psycopg2.Error) else [r[0] for r in visible]
check(
    "العقارُ ذو الإعلان المنشور مرئي",
    shown_id in seen,
    str(visible),
)
check(
    "والعقارُ بلا إعلانٍ منشور محجوب",
    hidden_id not in seen,
    str(visible),
)

print("\n=== 4. الفهرس المكاني فعّالٌ بعد النقل، لا مُعاد بناءه بصمت ===")

idx = q("""select i.relname, am.amname, n.nspname
           from pg_class t
           join pg_namespace n on n.oid = t.relnamespace
           join pg_index x on x.indrelid = t.oid
           join pg_class i on i.oid = x.indexrelid
           join pg_am am on am.oid = i.relam
           where t.relname = 'property' and n.nspname = 'catalog'
             and i.relname = 'property_location_idx'""")
check("property_location_idx في catalog وبـ GiST",
      idx == [("property_location_idx", "gist", "catalog")], str(idx))

# الوجودُ لا يكفي: فهرسٌ قائمٌ قد لا يُستعمل أصلاً. والخطةُ تُقرأ
# **بـ`search_path=pg_catalog`** فتُثبت الاثنين معاً — الفهرسَ، وأن الاستعلام
# لا يتّكل على مسارٍ ضمنيٍّ ليجد PostGIS.
PLAN = """explain (costs off)
  select id from catalog.property
  where public.st_dwithin(
          location,
          public.st_setsrid(public.st_makepoint(31.67, 30.73), 4326)::public.geography,
          2000)"""

plan_owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""),
                      options="-c search_path=pg_catalog")
plan_owner.autocommit = True
with plan_owner.cursor() as c:
    c.execute("set enable_seqscan = off")
    c.execute(PLAN)
    plan_text = "\n".join(r[0] for r in c.fetchall())
check("الاستعلامُ المكاني يستعمل الفهرس بعد النقل",
      "property_location_idx" in plan_text, plan_text)
check("وشرطُ الفهرس هو معامِل التقاطع المؤهَّل بمخططه",
      "OPERATOR(public.&&)" in plan_text or "public.&&" in plan_text, plan_text)

# وحقيقةٌ تُثبَّت هنا لئلا تُكتشف مرتين: **تحت RLS لا يُدفَع الشرطُ المكاني إلى
# الفهرس أصلاً** — شرطُ السياسة أمانيٌّ يسبق، وشرطُ المستعلِم ليس leakproof
# فيبقى مُرشِّحاً بعده. وهذا **سابقٌ للنقل لا ناتجٌ عنه**: كان كذلك في `public`.
# والمسحُ المتتابع صحيحُ النتيجة صامتُ الكلفة، ولذلك يُثبَّت بفحصٍ لا بتعليق.
svc_try("set enable_seqscan = off")
plan_svc = svc_q(PLAN)
svc_try("set enable_seqscan = on")
svc_plan_text = ("" if isinstance(plan_svc, psycopg2.Error)
                 else "\n".join(r[0] for r in plan_svc))
check("وتحت RLS يصير مسحاً متتابعاً — حقيقةٌ مثبَّتةٌ لا مفاجأة",
      "Seq Scan" in svc_plan_text, svc_plan_text or str(plan_svc))

print("\n=== 5. الاستعلام المكاني يُرجع ما يقع في النطاق وحده ===")

# نقطتا الاختبار على بعد نحو 1.3 كم. فنطاقُ 300 متر يُرجع الأقربَ وحده،
# ونطاقُ 5 كم يُرجعهما لو كانا مرئيَّين — والمرئيُّ واحدٌ بحكم السياسة.
near = svc_q("""select id from catalog.property
                where public.st_dwithin(
                  location,
                  public.st_setsrid(public.st_makepoint(31.67, 30.73), 4326)::public.geography,
                  %s)""", (300,))
check("نقطةٌ داخل 300 متر تُرجع العقارَ المرئي",
      not isinstance(near, psycopg2.Error) and [r[0] for r in near] == [shown_id],
      str(near))
far = svc_q("""select id from catalog.property
               where public.st_dwithin(
                 location,
                 public.st_setsrid(public.st_makepoint(31.00, 30.00), 4326)::public.geography,
                 %s)""", (1000,))
check("ونقطةٌ بعيدةٌ لا تُرجع شيئاً",
      not isinstance(far, psycopg2.Error) and far == [], str(far))

print("\n=== 6. المفاتيح الواردة تشير إلى catalog.property ===")

for child in ("listing", "event", "verification"):
    ref = q("""select n.nspname, cl.relname
               from pg_constraint c
               join pg_class t on t.oid = c.conrelid
               join pg_class cl on cl.oid = c.confrelid
               join pg_namespace n on n.oid = cl.relnamespace
               where c.contype = 'f' and t.relname = %s
                 and cl.relname = 'property'""", (child,))
    check(f"مفتاحُ {child} يشير إلى catalog.property",
          ref == [("catalog", "property")], str(ref))

bad = None
try:
    with owner.cursor() as c:
        c.execute("""insert into listing (property_id, owner_id, purpose, price)
                     values (%s, %s, 'sale'::public.listing_purpose, 1)""",
                  ("29000000-0000-4000-8000-0000000000ff", OWNER))
except psycopg2.Error as exc:
    bad = exc.pgcode
check("وإعلانٌ على عقارٍ غيرِ موجودٍ يُرفض", bad == "23503", str(bad))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
