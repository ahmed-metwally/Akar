"""بوّابةُ النشر: حدٌّ نافذٌ في القاعدة، لا نيّةٌ في طبقة خدمة.

المرجع: MELK-0004 (لا نشرَ بغير دليل ملكيةٍ مقبول) · MELK-0002 (المراجِعُ
الواحد المسمّى) · MELK-0005 (القاعدةُ المكتوبة إلزامية · ولا رفضَ آليّ) ·
MELK-0022 (الإسقاط المحلي لا الانضمام عبر الحدّ) · MELK-0007 (أولُ حدث سعر
عند النشر).

**وأهمُّ فحصٍ هنا هو السابع**: `update listings.listing set status='published'`
بدور التطبيق مباشرةً ⇒ `permission denied`. فبغيره تبقى البوّابةُ سطراً في
كودٍ يُنسى، ويكفي سكربتُ استيرادٍ متعجّل لتجاوزها كلِّها.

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


def service_conn(role):
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=role,
        password=os.environ.get("SERVICE_DB_PASSWORD", ""),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


SUF = uuid.uuid4().hex[:8]
REVIEWER, LISTER, STRANGER, ADMIN = (uuid.uuid4() for _ in range(4))
AREA = "EG007014"  # مركز أبوكبير

conn = owner_conn()
conn.autocommit = True
with conn.cursor() as c:
    # **يتولّى الاختبارُ دورَ المراجِع بدل أن يصطدم به.** `app_user_one_reviewer_idx`
    # يفرض مراجِعاً واحداً في أيِّ لحظة (MELK-0002)، فقاعدةٌ فيها مراجِعٌ من
    # تشغيلٍ سابق أو من زرعٍ تُسقِط الإدراجَ بـ`duplicate key`. ونزعُ الوسم عن
    # غيره هو بعينه ما تفعله الإدارةُ حين يتغيّر المراجِع.
    c.execute("update identity.app_user set is_reviewer = false where is_reviewer")
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name, is_reviewer, is_admin) values"
        " (%s,%s,'المراجِع','أحمد','علي','متولي',true,false),"
        " (%s,%s,'مُعلِن','أحمد','علي','متولي',false,false),"
        " (%s,%s,'غريب','سعيد','فهمي','رزق',false,false),"
        " (%s,%s,'إدارة','أحمد','علي','متولي',false,true)",
        (str(REVIEWER), f"+2015{SUF[:7]}", str(LISTER), f"+2016{SUF[:7]}",
         str(STRANGER), f"+2017{SUF[:7]}", str(ADMIN), f"+2018{SUF[:7]}"),
    )


def make_property(owner):
    with conn.cursor() as c:
        c.execute(
            "insert into catalog.property (owner_id, type, markaz, area_id, area_size,"
            " area_unit, location, approx_radius_m, attributes, public_listing_count,"
            " entered_by, entered_at, created_at)"
            # **والعدُّ واحدٌ لا صفر.** هذا الاختبارُ ينادي `publish_listing`
            # مباشرةً ليفحص بوّابةَ القاعدة، فيتخطّى `publish.apply_ownership_proof`
            # التي تضبط الإسقاطَ على `catalog` **قبل** النشر. وعقارٌ بعدٍّ صفر
            # وإعلانٌ منشور يجعل `total` يَعُدّ صفّاً تُسقطه الخلاصةُ من
            # `items` — فيُحمِّر فحصُ العدّاد في `test_listing_read` بصفوفٍ
            # خلّفها هذا الملف. والضبطُ هنا هو بعينه ما تفعله الخدمة.
            " values (%s,'apartment','أبوكبير',%s,120,'sqm',"
            "   public.st_point(31.67,30.72)::public.geography,500,'{}'::jsonb,1,"
            "   %s, now(), now()) returning id",
            (str(owner), AREA, str(ADMIN)),
        )
        return c.fetchone()[0]


def make_listing(prop, owner, purpose="sale", price=1000000, proven=False):
    with conn.cursor() as c:
        c.execute(
            "insert into listings.listing (property_id, owner_id, purpose, price,"
            " status, seller_type, ownership_proven, markaz, property_type, area_id,"
            " area_path, area_size, area_unit, entered_by, entered_at, created_at)"
            " values (%s,%s,%s,%s,'draft','owner',%s,'أبوكبير','apartment',%s,"
            "   array[%s,'EG007'],120,'sqm',%s, now(), now()) returning id",
            (str(prop), str(owner), purpose, price, proven, AREA, AREA, str(ADMIN)),
        )
        return c.fetchone()[0]


def as_user(cur, user):
    """**على مستوى الجلسة لا المعاملة.**

    `set_config(..., true)` يجعل القيمةَ محليّةَ المعاملة — وهو ما يفعله
    `_shared/db_identity.py` في الإنتاج، وهو الصواب هناك. لكنّ اتصالاً
    بـ`autocommit` يجعل كلَّ جملةٍ معاملةً وحدَها، فتُطرَح الهويةُ قبل الجملة
    التالية وتعود `app_current_user()` فارغةً.

    وقد أسقط ذلك هذا الملفَّ أولَ تشغيل: قرارُ المراجِع رُفض بـ«للمراجِع
    وحدَه» رغم أن الهويةَ مراجِع. **وأخطرُ منه أنه مرّر فقرةً أخرى لسببٍ
    خاطئ**: `publish_listing` نجحت بهويةٍ فارغة لأنها لا تفحص الهوية أصلاً.
    """
    cur.execute("select set_config('app.user_id', %s, false)", (str(user),))


def fails(fn):
    """ينجح الفحصُ حين **تسقط** العملية. ويرجع نصَّ الخطأ ليُقرأ."""
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        return str(exc)
    return None


print("=== 1. لا نشرَ بغير دليل ملكية ===")
prop1 = make_property(LISTER)
listing1 = make_listing(prop1, LISTER)

# ═══ البيئةُ تُعلَن جاهزةً جغرافياً قبل أيِّ نشر (MELK-0045 · #210) ═══
#
# `publish_listing` صار يَرُدُّ قبل كلِّ شرطٍ آخر إن لم تكن الحدودُ جاهزة، وهذا
# الملفُّ يفحص **الشروطَ الأخرى**: دليلَ الملكية والإيقافَ والإعلانَ المكرَّر.
# فبغير هذا السطر تَرُدُّ البوابةُ الأولى كلَّ حالةٍ هنا برسالتها هي، فتبدو
# الحالاتُ خضراءَ على سببٍ ليس سببَها.
#
# **ولا يُلمس المضلّع**: أرشيفُ COD-AB خمسون ميجابايت خارجَ المستودع. والقسمةُ
# مقصودة: `test_boundary_readiness` يُثبت أن **السجلَّ يُحسب بصدقٍ من البيانات**
# — بتحميلٍ اصطناعيٍّ يُلغى — وبقيةُ الملفات تأخذه مُسلَّماً. ولو أُعيد الفحصُ
# في كلِّ ملفٍّ لصار كلُّ فحصِ نشرٍ رهينةَ أرشيفٍ لا يملكه.
with owner_conn() as _bootstrap:
    _bootstrap.autocommit = True
    with _bootstrap.cursor() as _c:
        _c.execute(
            "insert into catalog.boundary_readiness"
            " (only_row, is_ready, failure, expected, with_geom,"
            "  invalid_geom, coverage_gaps)"
            " values (true, true, null,"
            "   (select count(*) from catalog.admin_area where level = 2),"
            "   (select count(*) from catalog.admin_area where level = 2), 0, 0)"
            " on conflict (only_row) do update"
            "   set is_ready = true, failure = null, checked_at = now()"
        )

svc = service_conn("akar_listings")
with svc:
    with svc.cursor() as c:
        as_user(c, LISTER)
        msg = fails(lambda: c.execute(
            "select * from listings.publish_listing(%s)", (str(listing1),)))
check("نشرٌ بلا ownership_proven مرفوض", msg is not None)
check("والرسالةُ تسمّي الشرطَ لا تقول «خطأ»",
      msg and "دليل ملكية" in msg, f"msg={msg!r}")
svc.close()

print("\n=== 2. الكتابةُ المباشرة على الحالة ممنوعةٌ بالصلاحية ===")
# **أهمُّ فحصٍ في الملف.** `0005_publish.sql` سحب `update` عن الجدول ومنح
# أعمدةَ المسوّدة وحدَها. وبغير هذا الفحص يَمرّ سحبٌ يُلغى في هجرةٍ قادمة
# بلا أن يقول شيء، فتصير البوّابةُ سطراً في كودٍ يُنسى.
svc = service_conn("akar_listings")
with svc:
    with svc.cursor() as c:
        as_user(c, LISTER)
        msg = fails(lambda: c.execute(
            "update listings.listing set status = 'published' where id = %s",
            (str(listing1),)))
check("update مباشرٌ على status مرفوض", msg is not None)
check("والسببُ انعدامُ الصلاحية لا سياسةُ صفوف",
      msg and "permission denied" in msg.lower(), f"msg={msg!r}")
svc.close()

svc = service_conn("akar_listings")
with svc:
    with svc.cursor() as c:
        as_user(c, LISTER)
        msg = fails(lambda: c.execute(
            "update listings.listing set price = 999 where id = %s", (str(listing1),)))
check("وتعديلُ السعر — عمودُ مسوّدةٍ ممنوح — يمرّ", msg is None, f"msg={msg!r}")
svc.close()

print("\n=== 3. الإسقاطُ ثم النشر ===")
svc = service_conn("akar_listings")
svc.autocommit = True
with svc.cursor() as c:
    as_user(c, LISTER)
    c.execute("select listings.record_ownership_proof(%s, %s)",
              (str(listing1), str(uuid.uuid4())))
    c.execute("select * from listings.publish_listing(%s)", (str(listing1),))
    row = dict(zip([d.name for d in c.description], c.fetchone()))
check("نُشر بعد الإسقاط", row["status"] == "published", f"status={row['status']}")
check("وتاريخُ النشر مكتوب", row["published_at"] is not None)

with conn.cursor() as c:
    c.execute("select count(*) from listings.price_event where listing_id = %s",
              (str(listing1),))
    events = c.fetchone()[0]
check("وأولُ حدثِ سعرٍ وُلد مع النشر (MELK-0007)", events == 1, f"events={events}")

# **إعادةُ النداء لا تُخطئ ولا تُكرِّر**: حلقاتُ الاستدراك تُعيد الإرسالَ بطبعها،
# ومزوّدو الدفع يُعيدون ردودَهم. فنداءٌ ثانٍ يجب أن يكون بلا أثر.
with svc.cursor() as c:
    as_user(c, LISTER)
    msg = fails(lambda: c.execute(
        "select * from listings.publish_listing(%s)", (str(listing1),)))
check("ونداءٌ ثانٍ على منشورٍ لا يُخطئ", msg is None, f"msg={msg!r}")
with conn.cursor() as c:
    c.execute("select count(*) from listings.price_event where listing_id = %s",
              (str(listing1),))
    again = c.fetchone()[0]
check("ولا يُكرِّر حدثَ السعر", again == 1, f"events={again}")
svc.close()

print("\n=== 4. إعلانٌ واحدٌ قائمٌ لكل (عقار، غرض) ===")
second = make_listing(prop1, LISTER, purpose="sale", price=1200000, proven=True)
svc = service_conn("akar_listings")
svc.autocommit = True
with svc.cursor() as c:
    as_user(c, LISTER)
    msg = fails(lambda: c.execute(
        "select * from listings.publish_listing(%s)", (str(second),)))
check("إعلانُ بيعٍ ثانٍ لنفس العقار مرفوض", msg is not None)
check("والرسالةُ تقول ما يُفعل",
      msg and "بنفس الغرض" in msg, f"msg={msg!r}")

# والإيجارُ غرضٌ آخر، فيُنشر (قصة 37).
rent = make_listing(prop1, LISTER, purpose="rent", price=5000, proven=True)
with svc.cursor() as c:
    as_user(c, LISTER)
    msg = fails(lambda: c.execute(
        "select * from listings.publish_listing(%s)", (str(rent),)))
check("وإعلانُ إيجارٍ لنفس العقار يُنشر", msg is None, f"msg={msg!r}")
svc.close()

print("\n=== 5. قرارُ المراجعة: للمراجِع وحدَه وبقاعدةٍ مكتوبة ===")
prop2 = make_property(LISTER)
with conn.cursor() as c:
    c.execute(
        "insert into verification.ownership_evidence (lister_id, property_id,"
        " primary_doc_kind)"
        " values (%s,%s,'registered_deed') returning id",
        (str(LISTER), str(prop2)),
    )
    evidence = c.fetchone()[0]

vsvc = service_conn("akar_verification")
vsvc.autocommit = True
with vsvc.cursor() as c:
    as_user(c, STRANGER)
    msg = fails(lambda: c.execute(
        "select * from verification.decide_evidence(%s,'approve','قاعدة',null)",
        (str(evidence),)))
check("غيرُ المراجِع لا يُقرِّر", msg is not None)
# بالقرار لا بكلمةٍ عربيةٍ تتصرّف: التأكيدُ الأول كان على «المراجِع» والنصُّ
# فيه «للمراجِع» — فحمّر على رسالةٍ صحيحة.
check("والرسالةُ تسمّي MELK-0002",
      msg and "MELK-0002" in msg, f"msg={msg!r}")

with vsvc.cursor() as c:
    as_user(c, REVIEWER)
    msg = fails(lambda: c.execute(
        "select * from verification.decide_evidence(%s,'approve','   ',null)",
        (str(evidence),)))
check("وقرارٌ بقاعدةٍ فارغةٍ مرفوض (MELK-0005)", msg is not None)
check("والرسالةُ تقول إنها إلزامية",
      msg and "إلزامية" in msg, f"msg={msg!r}")

with vsvc.cursor() as c:
    as_user(c, REVIEWER)
    msg = fails(lambda: c.execute(
        "select * from verification.decide_evidence(%s,'reject','قاعدة',null)",
        (str(evidence),)))
check("ورفضٌ بلا سببٍ للمُعلِن مرفوض (قصة 80)", msg is not None)

with vsvc.cursor() as c:
    as_user(c, REVIEWER)
    c.execute("select * from verification.decide_evidence(%s,'approve',"
              "'سندٌ مسجّل وعدّادٌ باسمه — القاعدةُ العامة.',null)", (str(evidence),))
    decided = dict(zip([d.name for d in c.description], c.fetchone()))
check("والقرارُ الصحيح يمرّ", decided["status"] == "approved")
check("ويحمل أثرَ المراجِع ووقتَه",
      str(decided["reviewed_by"]) == str(REVIEWER) and decided["reviewed_at"])

with vsvc.cursor() as c:
    as_user(c, REVIEWER)
    msg = fails(lambda: c.execute(
        "select * from verification.decide_evidence(%s,'reject','قاعدة','سبب')",
        (str(evidence),)))
check("وإثباتٌ محكومٌ فيه لا يُعاد الحكمُ عليه", msg is not None,
      f"msg={msg!r}")

print("\n=== 6. ولا كتابةَ مباشرةً على حالة الإثبات ===")
with vsvc.cursor() as c:
    as_user(c, REVIEWER)
    msg = fails(lambda: c.execute(
        "update verification.ownership_evidence set status='approved' where id=%s",
        (str(evidence),)))
check("update مباشرٌ على الإثبات مرفوض", msg is not None)
check("بانعدام الصلاحية لا بسياسة",
      msg and "permission denied" in msg.lower(), f"msg={msg!r}")
vsvc.close()

print("\n=== 7. التطبيعُ العربي وتجزئةُ الاسم ===")
# **ولا مطابقةَ عدّادٍ تُختبَر**: العدّادُ أُزيل من منظومة التحقق بالكامل
# (`db/verification/migrations/0006` · قرارُ ٢٥ ديسمبر). **والتطبيعُ يبقى
# مُختبَراً** لأن وظيفتَه المنصوصَ عليها باقية: مطابقةُ اسمِ المستند باسم
# البطاقة، وهي أولى إشارات التعارض في MELK-0043 (الحالة ٣).
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "tests.settings_test")
from verification.api import name_match  # noqa: E402

# «أ/إ/آ ← ا» و«ى ← ي» و«ة ← ه» وحذفُ الألقاب: بغيرها يُحال الواضحُ إلى
# المراجِع بلا داعٍ، وهو أضيقُ عنقٍ في المنتج (MELK-0002).
check("لقبٌ وهمزةٌ وألفٌ مقصورة لا تُغيّر الاسمَ بعد التطبيع",
      name_match.fold("الحاج محمد إبراهيم على حسن")
      == name_match.fold("محمد ابراهيم علي حسن"),
      f'{name_match.fold("الحاج محمد إبراهيم على حسن")}')
check("  و«فاطمة» = «فاطمه»", name_match.fold("فاطمة") == name_match.fold("فاطمه"))
check("  والاسمُ يُجزَّأ أربعةَ أجزاء",
      len(name_match.fold("محمد ابراهيم علي حسن")) == 4)
check("  واللقبُ في غير المقدمة اسمٌ لا لقب",
      name_match.fold("محمد الحاج") == ["محمد", "الحاج"])

# ═══ ولا بقايا للعدّاد في المخطط ولا في الكود ═══
# **وهذا هو اختبارُ الإزالة**: حذفٌ بلا اختبارٍ يترك عموداً ناجياً في قاعدةٍ
# قائمة، فيُقرأ بعد شهرٍ بياناتٍ صالحة.
with conn.cursor() as c:
    c.execute("select column_name from information_schema.columns"
              " where table_schema='verification' and table_name='ownership_evidence'")
    cols = {r[0] for r in c.fetchall()}
leftover = {c for c in cols if c.startswith(("meter_", "name_match_"))}
check("ولا عمودَ عدّادٍ باقٍ في الجدول", not leftover, f"leftover={sorted(leftover)}")

with conn.cursor() as c:
    c.execute("select typname from pg_type where typname in"
              " ('meter_kind','meter_relation','name_match_result')")
    types = {r[0] for r in c.fetchall()}
check("ولا معجمَ عدّادٍ باقٍ", not types, f"types={sorted(types)}")

# ═════════════ ولا تنظيفَ لصفوف السجلّات ═════════════
# **جُرِّب الحذفُ فسقط، وسقوطُه صواب.** `price_event` و`listing_event`
# و`evidence_event` مُضافةٌ فقط بمحفِّزٍ لا يستثني مالكَ الجدول — «لا حذف من
# قاعدة البيانات» (`db/README.md` قاعدة 1). واختبارٌ يحذف منها كان سيُجادل
# الثابتَ الذي يحرسه بقية الملف.
#
# فالاختبارُ **يُقصَر على صفوفه** بدل أن ينظّف: كلُّ تأكيدٍ أعلاه يسأل عن
# معرّفٍ وُلد في هذا التشغيل، فصفوفُ تشغيلٍ سابق لا تُغيّر نتيجته. والوسمُ
# الوحيد العامّ — المراجِعُ الواحد — يُنزَع أدناه، وهو عمودٌ عاديٌّ لا سجلّ.
with conn.cursor() as c:
    c.execute("update identity.app_user set is_reviewer = false where id = %s", (str(REVIEWER),))

print("\n=== الانحرافُ يقع، وحلقةُ الاستدراك تُصلحه ===")
# **العدُّ كان يَعُدّ ما تُسقطه الخلاصةُ بعده**، فظهر للباحث «4 إعلانات» فوق
# ثلاث بطاقات. وأمسكته لقطةٌ لا اختبار، فصار هذا الفحص.
#
# والسببُ ليس في العدّ: `property_read` تشترط `public_listing_count > 0`،
# و**`publish_listing()` تَنشر ولا تلمس ذلك الإسقاط** — لأنها لا تستطيع: هو في
# مخطط `catalog` بدورٍ آخر (MELK-0022). فمسارُ `apply_ownership_proof` يضبطه
# حولها، والنداءُ المباشر — كما في هذا الملف كلِّه — يتركه منحرفاً.
#
# فالانحرافُ **ثمنٌ مُقَرٌّ للحدّ، لا عطبٌ يُنكَر**. وما يجعله محتمَلاً شيئان:
# حلقةُ استدراكٍ تُصلحه، وفحصٌ يُثبت أنها تُصلحه فعلاً. وهذا الفحصُ يُثبت
# الاثنين: يُؤكّد أن النداءَ المباشر خلّف انحرافاً، ثم يُشغّل الحلقة، ثم يُؤكّد
# أنه ذهب. ولو صار `publish_listing` يوماً يضبط الإسقاطَ بنفسه، احمرّ أولُ
# تأكيدٍ هنا — وذلك خبرٌ سارّ يُقرأ لا عطبٌ يُسكَت.


def _drift():
    conn = owner_conn()
    conn.autocommit = True
    with conn.cursor() as cur:
        cur.execute("""
            select l.reference, p.public_listing_count,
                   (select count(*) from listings.listing x
                     where x.property_id = p.id and x.status = 'published')
              from listings.listing l
              join catalog.property p on p.id = l.property_id
             where l.status = 'published'
               and p.public_listing_count <> (
                     select count(*) from listings.listing x
                      where x.property_id = p.id and x.status = 'published')
        """)
        rows = cur.fetchall()
    conn.close()
    return rows


before = _drift()
check("النداءُ المباشر يُخلِّف إسقاطاً منحرفاً", bool(before),
      f"before={[(r[0], r[1], r[2]) for r in before]}")

# الحلقةُ نفسُها التي يُنادَى بها في التشغيل: تُحسب على `listings` وتُكتب على
# `catalog`، فلا انضمامَ عبر الحدّ.
repair = owner_conn()
repair.autocommit = True
with repair.cursor() as cur:
    cur.execute("""
        update catalog.property p
           set public_listing_count = (
                 select count(*) from listings.listing x
                  where x.property_id = p.id and x.status = 'published')
         where p.public_listing_count <> (
                 select count(*) from listings.listing x
                  where x.property_id = p.id and x.status = 'published')
    """)
repair.close()

after = _drift()
check("وحلقةُ الاستدراك تُصلحه بالكامل", not after,
      f"after={[(r[0], r[1], r[2]) for r in after]}")

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
