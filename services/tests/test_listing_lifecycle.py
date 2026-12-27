"""دورةُ حياة الإعلان: الحالاتُ الثمانُ، والفترةُ السوقية، والنبضة.

المرجع: تذكرة ١٠/٠٩ · `spec.md` سطر ٥٧١–٥٨٧ و٧١٧ و١٠٢٨ · `SYSTEM.md` §٢.

**والمواصفةُ خالفت التذكرةَ فاتُّبعت المواصفة**: `under_review` لا
`pending_review`، ومعها حالةٌ تاسعةٌ `suspended` لا تذكرها التذكرة.

وما يفحصه `test_publish_path` لا يُعاد هنا: سحبُ `update` عن `status` مُثبَتٌ
هناك. وهنا ما بعده — أن الانتقالات نفسَها تحفظ ما تدّعيه.

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import sys
import uuid
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def owner_conn():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("MIGRATION_DB_PASSWORD",
                                os.environ.get("POSTGRES_PASSWORD", "")),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


def fails(fn):
    try:
        fn()
        return None
    except Exception as exc:  # noqa: BLE001
        return str(exc)


SUF = uuid.uuid4().hex[:8]
OWNER, ADMIN = uuid.uuid4(), uuid.uuid4()
AREA = "EG007014"  # مركز أبوكبير

conn = owner_conn()
conn.autocommit = True
with conn.cursor() as c:
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name, is_admin) values"
        " (%s,%s,'مُعلِن','أحمد','علي','متولي',false),"
        " (%s,%s,'إدارة','أحمد','علي','متولي',true)",
        (str(OWNER), f"+2019{SUF[:7]}", str(ADMIN), f"+2010{SUF[:7]}"),
    )


def make_property():
    with conn.cursor() as c:
        c.execute(
            "insert into catalog.property (owner_id, type, markaz, area_id, area_size,"
            " area_unit, location, approx_radius_m, attributes, public_listing_count,"
            " entered_by, entered_at, created_at)"
            " values (%s,'apartment','أبوكبير',%s,120,'sqm',"
            "   public.st_point(31.67,30.72)::public.geography,500,'{}'::jsonb,1,"
            "   %s, now(), now()) returning id",
            (str(OWNER), AREA, str(ADMIN)),
        )
        return c.fetchone()[0]


def make_listing(prop, purpose="sale", status="draft", proven=True):
    with conn.cursor() as c:
        c.execute(
            "insert into listings.listing (property_id, owner_id, purpose, price,"
            " status, seller_type, ownership_proven, markaz, property_type, area_id,"
            " area_path, area_size, area_unit, entered_by, entered_at, created_at,"
            " published_at)"
            " values (%s,%s,%s,1000000,%s,'owner',%s,'أبوكبير','apartment',%s,"
            "   array[%s,'EG007'],120,'sqm',%s, now(), now(),"
            "   case when %s = 'published' then now() end) returning id",
            (str(prop), str(OWNER), purpose, status, proven, AREA, AREA,
             str(ADMIN), status),
        )
        return c.fetchone()[0]


def run(sql, *params):
    """لِما لا يُرجع صفّاً — `insert` بلا `returning`."""
    with conn.cursor() as c:
        c.execute(sql, params or None)


def one(sql, *params):
    with conn.cursor() as c:
        c.execute(sql, params or None)
        row = c.fetchone()
        return row[0] if row else None


print("\n=== 1. الحالاتُ الثمانُ كما في المواصفة، ولا أثرَ للثلاث المُستبدَلة ===")
labels = one("select array_agg(enumlabel::text order by enumsortorder)"
             " from pg_enum e join pg_type t on t.oid=e.enumtypid"
             " join pg_namespace n on n.oid=t.typnamespace"
             " where t.typname='listing_status' and n.nspname='listings'")
check("الحالاتُ الثمانُ بترتيب المواصفة",
      labels == ['draft', 'under_review', 'rejected', 'awaiting_payment',
                 'published', 'hidden', 'archived', 'suspended'], f"got={labels}")
check("و`pending_payment` و`expired` و`cancelled` انتهت",
      not ({'pending_payment', 'expired', 'cancelled'} & set(labels or [])))
# **والنوعُ القديمُ في `public` حُذف**، فلا يبقى نوعان باسمٍ واحدٍ يلتبسان.
check("ولا نوعَ قديمٌ باقٍ في public",
      one("select count(*) from pg_type t join pg_namespace n on n.oid=t.typnamespace"
          " where t.typname='listing_status' and n.nspname='public'") == 0)

print("\n=== 2. المؤرشفُ له سببٌ دائماً، وغيرُه بلا سبب ===")
prop = make_property()
draft = make_listing(prop, status="draft")
msg = fails(lambda: run(
    "update listings.listing set status='archived' where id=%s", str(draft)))
check("أرشفةٌ بلا سببٍ مرفوضة", msg and "listing_archived_has_reason" in msg,
      f"msg={(msg or '')[:90]}")
msg = fails(lambda: run(
    "update listings.listing set archive_reason='sold' where id=%s", str(draft)))
check("وسببٌ على غير مؤرشفٍ مرفوضٌ كذلك",
      msg and "listing_archived_has_reason" in msg, f"msg={(msg or '')[:90]}")

print("\n=== 3. حدثُ السعر لا يُعدَّل ولا يُحذف — على مستوى القاعدة ===")
pub = make_listing(make_property(), status="published")
pe = one("select id from listings.price_event where listing_id=%s", str(pub))
if pe is None:
    with conn.cursor() as c:
        c.execute("insert into listings.price_event (property_id, listing_id, price,"
                  " purpose) select property_id, id, price, purpose"
                  " from listings.listing where id=%s returning id", (str(pub),))
        pe = c.fetchone()[0]
msg = fails(lambda: run("update listings.price_event set price=1 where id=%s", str(pe)))
check("UPDATE على حدث السعر يفشل", msg is not None, "لم يفشل")
check("  ومن المحفِّز لا من الصلاحية", msg and "append" in msg.lower()
      or (msg and "لا يُعدَّل" in msg) or (msg and "تاريخ" in msg), f"msg={(msg or '')[:80]}")
msg = fails(lambda: run("delete from listings.price_event where id=%s", str(pe)))
check("DELETE على حدث السعر يفشل", msg is not None, "لم يفشل")

print("\n=== 4. الفترةُ السوقية سلسلةٌ لا حقلان ===")
check("جدولُ market_period قائم",
      one("select count(*) from pg_tables where schemaname='listings'"
          " and tablename='market_period'") == 1)
check("والنشرُ فتح فترةً تلقائياً",
      one("select count(*) from listings.market_period where listing_id=%s", str(pub)) == 1)
# سلسلة: فترةٌ مغلقةٌ ثم أخرى مفتوحةٌ على نفس (العقار، الغرض) — وهذا جوهرُ
# «سلسلةٌ لا حقل»: العقارُ يُعرض ويخرج ويعود.
p2 = make_property()
with conn.cursor() as c:
    c.execute("insert into listings.market_period (property_id, purpose, started_at,"
              " ended_at, end_reason) values (%s,'sale', now()-interval '400 days',"
              " now()-interval '300 days','withdrawn'), (%s,'sale',"
              " now()-interval '200 days', now()-interval '100 days','sold')",
              (str(p2), str(p2)))
    c.execute("insert into listings.market_period (property_id, purpose) values (%s,'sale')",
              (str(p2),))
check("فترتان مغلقتان ومفتوحةٌ على نفس العقار",
      one("select count(*) from listings.market_period where property_id=%s", str(p2)) == 3)
msg = fails(lambda: run("insert into listings.market_period (property_id, purpose)"
                        " values (%s,'sale')", str(p2)))
check("ولا فترتان مفتوحتان معاً", msg and "market_period_one_open" in msg,
      f"msg={(msg or '')[:80]}")
# **ولكلِّ غرضٍ فترتُه**: الوحدةُ تُعرض للبيع وللإيجار في آنٍ واحد.
msg = fails(lambda: run("insert into listings.market_period (property_id, purpose)"
                        " values (%s,'rent')", str(p2)))
check("والإيجارُ فترةٌ مستقلةٌ عن البيع", msg is None, f"msg={(msg or '')[:80]}")

print("\n=== 5. منشور ⇄ متخفٍّ، والرجوعُ بضغطة ===")
one("select listings.hide_listing(%s)", str(pub))
check("التخفّي يُغيّر الحالة",
      one("select status::text from listings.listing where id=%s", str(pub)) == 'hidden')
check("  وإعادةُ النداء لا تُخطئ (إيدمبوتنسيّة)",
      fails(lambda: one("select listings.hide_listing(%s)", str(pub))) is None)
# **المتخفّي خارجَ الفهرس الفريد عمداً**: يعود بضغطة، ولا يصحّ أن يمنع إعلاناً
# جديداً على الوحدة نفسِها وهو غيرُ ظاهرٍ لأحد.
rival = make_listing(prop, purpose="rent", status="published")
idx = one("select indexdef from pg_indexes where indexname='listing_one_active_idx'") or ""
check("والفهرسُ الفريدُ على المنشور وحدَه",
      "UNIQUE" in idx and "property_id, purpose" in idx
      and "'published'" in idx and "hidden" not in idx, f"got={idx[-70:]}")
one("select listings.unhide_listing(%s)", str(pub))
check("والرجوعُ يُعيد النشر",
      one("select status::text from listings.listing where id=%s", str(pub)) == 'published')

print("\n=== 6. الأرشفةُ نهائيةٌ وتُغلق الفترة ===")
one("select listings.archive_listing(%s,'sold')", str(pub))
row = one("select status::text||'/'||archive_reason::text from listings.listing where id=%s",
          str(pub))
check("مؤرشفٌ بسبب البيع", row == 'archived/sold', f"got={row}")
check("والفترةُ أُغلقت بنفس السبب",
      one("select end_reason::text from listings.market_period where listing_id=%s",
          str(pub)) == 'sold')
msg = fails(lambda: one("select listings.unhide_listing(%s)", str(pub)))
check("ولا رجوعَ من الأرشفة", msg is not None, "رجع!")
msg = fails(lambda: one("select listings.hide_listing(%s)", str(pub)))
check("ولا تخفٍّ منها", msg is not None, "تخفّى!")

print("\n=== 7. المسوّدةُ ← المراجعةُ ← الرفضُ نهائي ===")
one("select listings.submit_for_review(%s)", str(draft))
check("رُفعت للمراجعة",
      one("select status::text from listings.listing where id=%s", str(draft)) == 'under_review')
msg = fails(lambda: one("select listings.reject_listing(%s,'')", str(draft)))
check("ولا رفضَ بغير سببٍ مكتوب", msg is not None and "سبب" in msg, f"msg={(msg or '')[:70]}")
one("select listings.reject_listing(%s,'المستند لا يخصّ هذه الوحدة')", str(draft))
check("رُفض بسببٍ مسجَّل",
      one("select status::text from listings.listing where id=%s", str(draft)) == 'rejected')
check("والسببُ في سجلّ الأحداث",
      one("select payload->>'note' from listings.listing_event"
          " where listing_id=%s and type='listing.rejected'", str(draft)) is not None)
msg = fails(lambda: one("select listings.submit_for_review(%s)", str(draft)))
check("والمرفوضُ لا يُعاد رفعُه", msg is not None, "أُعيد!")

print("\n=== 8. النبضةُ: واحدةٌ لكل نافذة، وردٌّ لا يُبدَّل ===")
beat = make_listing(make_property(), status="published")
ping = one("select id from listings.send_heartbeat(%s)", str(beat))
ping2 = one("select id from listings.send_heartbeat(%s)", str(beat))
check("تشغيلتان على نفس النافذة ⇒ نبضةٌ واحدة", ping == ping2, f"{ping} vs {ping2}")
msg = fails(lambda: run("update listings.heartbeat_ping set sent_at=now() where id=%s",
                        str(ping)))
check("ولا يُعدَّل من النبضة إلا الردّ", msg is not None and "الردُّ" in msg,
      f"msg={(msg or '')[:70]}")
one("select listings.answer_heartbeat(%s,'still_listed')", str(ping))
msg = fails(lambda: one("select listings.answer_heartbeat(%s,'sold')", str(ping)))
check("والردُّ مكتوبٌ مرةً لا يُبدَّل", msg is not None, "بُدِّل!")
msg = fails(lambda: run("delete from listings.heartbeat_ping where id=%s", str(ping)))
check("ولا تُحذف النبضة", msg is not None, "حُذفت!")
check("و«لسه معروض» لا يُغيّر الحالة",
      one("select status::text from listings.listing where id=%s", str(beat)) == 'published')

print("\n=== 9. التجاهلُ يُخفي ولا يُؤرشف ===")
# `spec.md` سطر ١٠٢٨ حرفياً: «التجاهل ⇒ hidden لا archived ومعه HeartbeatIgnored».
# والخلطُ بينهما يَعُدّ كلَّ مُهمِلٍ بائعاً، فيُفسد أهمَّ مؤشرٍ في المنتج.
ping = one("select id from listings.send_heartbeat(%s)", str(beat))
one("select listings.answer_heartbeat(%s,'no_reply')", str(ping))
check("بلا ردٍّ ⇒ متخفٍّ",
      one("select status::text from listings.listing where id=%s", str(beat)) == 'hidden')
check("  ولا أرشفة",
      one("select archive_reason from listings.listing where id=%s", str(beat)) is None)
check("  وحدثُه `heartbeat_ignored` لا `hidden`",
      one("select count(*) from listings.listing_event where listing_id=%s"
          " and type='listing.heartbeat_ignored'", str(beat)) == 1)

print("\n=== 10. «اتباعت» تُؤرشف بسببه ===")
sold = make_listing(make_property(), status="published")
one("select listings.answer_heartbeat((select id from listings.send_heartbeat(%s)),'sold')",
    str(sold))
check("اتباعت ⇒ مؤرشفٌ بـ sold",
      one("select status::text||'/'||archive_reason::text from listings.listing"
          " where id=%s", str(sold)) == 'archived/sold')

print("\n=== 11. سحبُ الصلاحية بالترتيب: الجدولُ ثم الأعمدة ===")
# **وصفةٌ تحقّق منها سبك ٠٣**: سحبٌ على مستوى العمود **لا أثرَ له** بعد منحٍ على
# مستوى الجدول. فالفحصُ ليس «هل `status` ممنوع» بل «هل المنحةُ أعمدةٌ مسمّاة».
cols = one("select array_agg(column_name order by column_name)"
           " from information_schema.column_privileges"
           " where table_schema='listings' and table_name='listing'"
           "   and grantee='akar_listings' and privilege_type='UPDATE'")
check("منحةُ UPDATE أعمدةٌ مسمّاةٌ لا الجدول", cols is not None and len(cols) > 0)
check("و`status` ليس منها", cols is not None and 'status' not in cols, f"got={cols}")
check("و`archive_reason` ليس منها كذلك",
      cols is not None and 'archive_reason' not in cols, f"got={cols}")

print(f"\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
