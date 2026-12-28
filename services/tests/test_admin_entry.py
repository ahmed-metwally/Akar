"""مسارُ الإدخال الإداري: أثرٌ لا يُفلت، وبوّابةُ ملكيةٍ لا تُتجاوز.

المرجع: تذكرة `.scratch/15-web-client/issues/02` · MELK-0004 (دليلُ الملكية
يحرس النشر) · MELK-0007 و MELK-0013 (ألّا يلوّث المُدخَلُ إدارياً أيَّ قياس) ·
MELK-0022 (الإسقاط المحلي) · MELK-0025 (لا سطحَ إداريٍّ على الـ Gateway العام).

يحتاج Postgres نافذاً بعد `db/apply.sh`.
"""
import os
import re
import subprocess
import sys
import uuid
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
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
        password=os.environ.get("MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")),
        dbname=os.environ.get("DB_NAME", "akar"),
    )


SUF = uuid.uuid4().hex[:8]
ADMIN, OWNER, STRANGER = (uuid.uuid4() for _ in range(3))

conn = owner_conn()
conn.autocommit = True
with conn.cursor() as c:
    c.execute(
        "insert into identity.app_user (id, phone, given_name, father_name,"
        " grandfather_name, family_name, is_admin) values"
        " (%s,%s,'إدارة','أحمد','علي','متولي',true),"
        " (%s,%s,'مالك','أحمد','علي','متولي',false),"
        " (%s,%s,'غريب','سعيد','فهمي','رزق',false)",
        (str(ADMIN), f"+2012{SUF[:7]}", str(OWNER), f"+2013{SUF[:7]}",
         str(STRANGER), f"+2014{SUF[:7]}"),
    )

env = {
    **os.environ,
    "PYTHONPATH": f"{ROOT}{os.pathsep}{ROOT / 'catalog_listings'}",
    "DJANGO_SECRET_KEY": os.environ.get("DJANGO_SECRET_KEY", "test-only"),
    # **الأمرُ يطبع عربيةً، والأنبوبُ على وِندوز افتراضُه cp1252** — فيسقط
    # الأمرُ نفسُه بـ`UnicodeEncodeError` عند الطباعة لا عند العمل: الصفُّ
    # يُدرَج فعلاً، والاختبارُ يقرأ `returncode != 0` فيحسبه فشلاً. وهو نفسُ
    # عائلةِ `PGCLIENTENCODING` في `apply.sh`: بيئةٌ لا منطق.
    "PYTHONIOENCODING": "utf-8",
}
run = subprocess.run(
    [sys.executable, str(ROOT / "catalog_listings" / "manage.py"), "enter_listing",
     "--admin-id", str(ADMIN), "--owner-id", str(OWNER),
     "--area-id", "EG007014", "--type", "house", "--area", "200",
     "--purpose", "sale", "--price", "2200000", "--rooms", "4",
     "--lat", "30.728", "--lon", "31.671", "--note", "اختبار"],
    capture_output=True, text=True, env=env, encoding="utf-8", errors="replace",
)

print("\n=== 1. الأمرُ يُدخل، ولا يَنشر ===")
check("نجح الإدخال", run.returncode == 0, run.stderr[-300:])
check("والحالةُ draft في مخرجه", "draft" in run.stdout, run.stdout)

with conn.cursor() as c:
    c.execute("select id, status, entered_by, entered_at, ownership_proven"
              " from listings.listing where entered_by = %s", (str(ADMIN),))
    row = c.fetchone()
check("وصفُّ الإعلان موجود", row is not None)
listing_id = row[0] if row else None
check("حالتُه draft لا published", row and row[1] == "draft", str(row))
check("ودليلُ الملكية غيرُ مُدَّعى", row and row[4] is False)

print("\n=== 2. الأثرُ كاملٌ على الصفّين ===")
check("أثرُ الإعلان: مَن ومتى", row and row[2] is not None and row[3] is not None)
with conn.cursor() as c:
    c.execute("select entered_by, entered_at from catalog.property"
              " where entered_by = %s", (str(ADMIN),))
    prop = c.fetchone()
check("وأثرُ العقار كذلك", prop is not None and prop[0] is not None and prop[1] is not None)
with conn.cursor() as c:
    c.execute("select count(*) from listings.listing"
              " where entered_by is null and id = %s", (str(listing_id),))
    untraced = c.fetchone()[0]
check("ويُستبعد المُدخَلُ إدارياً من أي تجميع بعمودٍ واحد", untraced == 0)

print("\n=== 3. كلُّ إدخالٍ حدثٌ في السجل، بهوية المُدخِل ===")
with conn.cursor() as c:
    c.execute("select type, actor_id, payload from listings.listing_event"
              " where listing_id = %s", (str(listing_id),))
    events = c.fetchall()
check("حدثٌ واحدٌ على الأقل", len(events) >= 1, str(events))
check("نوعُه admin_entered", any(e[0] == "admin_entered" for e in events))
check("وهويةُ المُدخِل فيه", any(str(e[1]) == str(ADMIN) for e in events))

print("\n=== 4. لا نشرَ بلا دليلِ ملكيةٍ مقبول، أياً كان مَن أدخله ===")
# بدور الهجرات — أوسعُ من أي دورِ خدمة. فإن رفض هذا، رفض ما دونه.
denied = None
try:
    with conn.cursor() as c:
        c.execute("update listings.listing set status='published', published_at=now()"
                  " where id = %s", (str(listing_id),))
except psycopg2.Error as exc:
    denied = exc.pgcode
check("القاعدةُ ترفض النشر بلا دليل", denied == "23514", f"pgcode={denied}")

with conn.cursor() as c:
    c.execute("update listings.listing set ownership_proven = true where id = %s",
              (str(listing_id),))
    c.execute("update listings.listing set status='published', published_at=now()"
              " where id = %s", (str(listing_id),))
    c.execute("select status from listings.listing where id = %s", (str(listing_id),))
    published = c.fetchone()[0]
check("وتقبله بعد الدليل", published == "published")

print("\n=== 5. السجلُّ مُضافٌ فقط ===")
denied = None
try:
    with conn.cursor() as c:
        c.execute("update listings.listing_event set type='x' where listing_id=%s",
                  (str(listing_id),))
except psycopg2.Error as exc:
    denied = str(exc)
check("لا يُعدَّل حدث", denied is not None and "مُضاف فقط" in denied, str(denied)[:120])

print("\n=== 6. لا كتابةَ إداريةٍ بلا أثر ===")
svc = psycopg2.connect(
    host=os.environ.get("DB_HOST", "localhost"), port=os.environ.get("DB_PORT", "5433"),
    user="akar_listings", password=os.environ.get("SERVICE_DB_PASSWORD", ""),
    dbname=os.environ.get("DB_NAME", "akar"),
)
with conn.cursor() as c:
    c.execute("select id from catalog.property where entered_by = %s limit 1", (str(ADMIN),))
    pid = c.fetchone()[0]
denied = None
try:
    with svc, svc.cursor() as c:
        c.execute("select set_config('app.user_id', %s, true)", (str(ADMIN),))
        c.execute(
            "insert into listings.listing (id, property_id, owner_id, purpose, price,"
            " status, seller_type) values (gen_random_uuid(), %s, %s, 'sale', 1, 'draft','owner')",
            (str(pid), str(OWNER)),
        )
except psycopg2.Error as exc:
    denied = exc.pgcode
# **الأثرُ شرطُ الكتابة لا عادةٌ حسنة**: صفٌّ إداريٌّ بلا وسمٍ يرفضه RLS نفسه،
# فلا يحرسه انتباهُ من يكتب سكربتَ استيراد.
check("RLS يرفض إدخالاً إدارياً بلا وسم", denied == "42501", f"pgcode={denied}")
svc.close()

print("\n=== 7. لا سطحَ إداريٍّ على الـ Gateway العام ===")
contract = (ROOT.parent / "contracts" / "openapi.yaml").read_text(encoding="utf-8")
check("لا مسارَ إدخالٍ في العقد",
      not any(w in contract for w in ("enter_listing", "admin", "/internal")),
      "admin path in contract")
check("والمسارُ أمرُ إدارةٍ لا نقطةَ HTTP",
      (ROOT / "catalog_listings" / "api" / "management" / "commands"
       / "enter_listing.py").exists())

print("\n=== 8. نموذجُ القراءة لا يحمل ما لا يُعرض ===")
# على الحقول المُعلَنة لا على نصّ الملف: التوثيقُ هنا **يشرح غيابَ** `location`،
# فبحثٌ نصّيٌّ ساذج يصطاد شرحَ الغياب ويعدّه حضوراً.
read_models = (ROOT / "catalog_listings" / "api" / "models.py").read_text(encoding="utf-8")
declared = set(re.findall(r"^\s{4}(\w+)\s*=\s*(?:models|gis)\.", read_models, re.M))
# **و`location` خرج من هذه القائمة بقرارِ ٢٤ ديسمبر** (`catalog/0017_exact_location.sql`
# · MELK-0050): دبوسٌ على الموضع الدقيق لا دائرة. وكان هنا لأن `0002` أضاف
# `approx_center` مُزاحاً و«ما لا يُحمَل لا يُسرَّب». **فبقاؤه هنا حراسةُ حالةٍ
# انتهت** — وهو بعينه ما كان في `test_verification_schema` قبل `#220`.
# **والثمنُ مُقَرٌّ به في `0017` نصّاً**: الموضعُ علنيٌّ لكلِّ زائرٍ بلا تسجيل.
for field in ("entered_by", "ownership_proven", "ownership_decision"):
    check(f"`{field}` ليس حقلاً في نموذج القراءة", field not in declared,
          f"declared={sorted(declared)}")
check("والنموذجُ ليس فارغاً، فالفحصُ أعلاه ليس خاوياً", len(declared) > 8)
for module in ("read.py", "views.py"):
    text = (ROOT / "catalog_listings" / "api" / module).read_text(encoding="utf-8")
    check(f"ولا يُستورَد نموذجُ الكتابة في {module}", "write_models" not in text)

print("\n=== 9. ولا يترك هذا الاختبارُ انحرافاً يُفشل غيرَه ===")
# **هذا البندُ وُلد من عطبٍ حقيقيّ** (٢٦ ديسمبر ٢٠٢٦): البندُ ٤ أعلاه ينشر
# الإعلانَ بـSQL خام — `update listings.listing set status='published'` — لأن
# المقصودَ هناك هو قيدُ القاعدة لا مسارُ النشر. **لكنّ `publish.py` هو من يكتب
# `public_listing_count`**، فالنشرُ الخامُ يترك العقارَ بعدٍّ صفر.
#
# وعقارٌ عدُّه صفر لا يُقرأ (`public_listing_count > 0`)، و`read.feed` **يُسقط
# الصفَّ من `items` ويُبقيه في `total`** — بقصدٍ صريح: بطاقةٌ نصفُها فارغ أسوأ
# من صفٍّ غائب. فكان الأثرُ أن `test_listing_read` يفشل بـ«6 ≠ 5» **في كلِّ
# جولةٍ تالية**، بلا صلةٍ ظاهرةٍ بهذا الملف، وكان `docker compose down -v`
# يُخفيه. أي: الطقمُ كان يعمل مرةً واحدةً لكلِّ قاعدة.
#
# **فلا يُصحَّح بتنظيفِ صفٍّ، بل بتشغيل الاستدراك نفسِه** — وهو مسارٌ لم يكن
# مُختبَراً أصلاً رغم أن `MELK-0022` يسنده: الكتابتان على اتصالين بلا معاملةٍ
# تجمعهما، فالانحرافُ احتمالُ إنتاجٍ لا أثرُ اختبار.
with conn.cursor() as c:
    c.execute("select property_id from listings.listing where id = %s", (str(listing_id),))
    published_property = c.fetchone()[0]


def projection():
    with conn.cursor() as c:
        c.execute(
            "select p.public_listing_count,"
            " (select count(*) from listings.listing l"
            "   where l.property_id = p.id and l.status = 'published')"
            " from catalog.property p where p.id = %s", (str(published_property),))
        return c.fetchone()


stored, actual = projection()
# **والانحرافُ يُؤكَّد قبل تصحيحه**: حارسٌ على حالةٍ لا تقع هو حارسٌ خاوٍ يمرّ
# أبداً — وهو بعينه ما كان في `#220` قبل استبداله.
check("الإسقاطُ منحرفٌ بعد نشرٍ خام — فالحارسُ ليس خاوياً",
      stored != actual, f"stored={stored} actual={actual}")

fix = subprocess.run(
    [sys.executable, str(ROOT / "catalog_listings" / "manage.py"),
     "reconcile_listing_counts", "--actor-id", str(ADMIN)],
    capture_output=True, text=True, env=env, encoding="utf-8", errors="replace",
)
check("وأمرُ الاستدراك ينجح", fix.returncode == 0, fix.stderr[-300:])
stored, actual = projection()
check("ويُطابق الإسقاطَ بالإعلانات المنشورة",
      stored == actual, f"stored={stored} actual={actual}")

# **ولا يبقى عقارٌ منحرفٌ في القاعدة كلِّها** — لا هذا وحدَه. فالطقمُ يُسلِّم
# قاعدةً نظيفةً لمن بعده، وهو شرطُ أن يعمل أكثرَ من مرة.
# **والحالةُ التي كان الأمرُ يَعمى عنها**: عقارٌ عدُّه غيرُ صفرٍ وليس له صفُّ
# إعلانٍ واحد. كان يُبنى مدى الأمر من صفوف `listing` وحدها، فلا يُزار أبداً —
# وهو مقروءٌ طوال ذلك في القائمة العامة بشرط `public_listing_count > 0` ولا
# إعلانَ خلفه. رُصدت على قاعدةٍ حقيقية في ٢٧ ديسمبر، فصار لها حارس.
with conn.cursor() as c:
    c.execute(
        "select p.id from catalog.property p where not exists"
        " (select 1 from listings.listing l where l.property_id = p.id) limit 1")
    orphan = c.fetchone()

if orphan is None:
    # لا صفَّ تُبنى عليه الحالة، ولا يُفتعَل عقارٌ بأعمدةٍ مولَّدةٍ لأجل فحص.
    print("  SKIP  عقارٌ بلا صفِّ إعلانٍ غيرُ موجودٍ في هذه القاعدة")
else:
    with conn.cursor() as c:
        c.execute("update catalog.property set public_listing_count = 1"
                  " where id = %s", (str(orphan[0]),))
    again = subprocess.run(
        [sys.executable, str(ROOT / "catalog_listings" / "manage.py"),
         "reconcile_listing_counts", "--actor-id", str(ADMIN)],
        capture_output=True, text=True, env=env, encoding="utf-8", errors="replace",
    )
    check("والاستدراكُ ينجح على الحالة الثانية", again.returncode == 0,
          again.stderr[-300:])
    with conn.cursor() as c:
        c.execute("select public_listing_count from catalog.property where id = %s",
                  (str(orphan[0]),))
        now = c.fetchone()[0]
    check("ويَبلغ عقاراً عدُّه غيرُ صفرٍ وبلا صفِّ إعلانٍ أصلاً", now == 0,
          f"بقي {now} — مقروءٌ في القائمة بلا إعلانٍ خلفه")

DRIFT = (
    "select p.id, p.public_listing_count,"
    " (select count(*) from listings.listing l"
    "   where l.property_id = p.id and l.status = 'published'),"
    " (select count(*) from listings.listing l"
    "   where l.property_id = p.id)"
    " from catalog.property p where p.public_listing_count <>"
    " (select count(*) from listings.listing l"
    "   where l.property_id = p.id and l.status = 'published')")

with conn.cursor() as c:
    c.execute(DRIFT)
    left = c.fetchall()

# **وما يتركه الأمرُ وراءه يُسمّى لا يُعدّ.** «منحرف=1» سؤالٌ بلا جواب، والسطرُ
# أدناه يقول أيَّ عقارٍ وكم وكم إعلاناً له أصلاً — ومنه يُعرف إن كان العجزُ في
# الأمر أم بقيةَ تشغيلٍ سابق. **و`reconcile_counts` يَبني قائمتَه من صفوف
# `listing`**، فعقارٌ بعدٍّ غيرِ صفرٍ **وبلا صفِّ إعلانٍ واحد** لا يمرّ عليه أبداً:
# يبقى مقروءاً بلا إعلان، والأمرُ يقول «الإسقاطُ مطابق: لا تصحيح».
for pid, stored_n, published_n, any_n in left:
    print(f"        · {pid}: مخزَّن={stored_n} منشور={published_n} إعلاناته={any_n}"
          + ("  ← بلا صفِّ إعلانٍ أصلاً: خارجَ مدى الأمر" if any_n == 0 else ""))
check("وأمرُ الاستدراك لم يترك عقارَ هذا الاختبار منحرفاً",
      all(str(pid) != str(published_property) for pid, *_ in left), str(left)[:140])

# **والقاعدةُ تُسلَّم نظيفةً مهما كان مصدرُ الانحراف**: هذا هو غرضُ البند — ألّا
# يُفشل هذا الملفُّ غيرَه. فما لم يبلغه الأمرُ يُكنَس بدور الهجرات، وهو وحدَه من
# يرى كلَّ صفّ. والكنسُ يُعلَن بعدده، فلا يُخفي عجزاً في الأمر بل يُظهره.
if left:
    with conn.cursor() as c:
        c.execute(
            "update catalog.property p set public_listing_count ="
            " (select count(*) from listings.listing l"
            "   where l.property_id = p.id and l.status = 'published')"
            " where p.public_listing_count <>"
            " (select count(*) from listings.listing l"
            "   where l.property_id = p.id and l.status = 'published')")
        print(f"        كُنس {c.rowcount} عقاراً بدور الهجرات بعد الأمر.")

with conn.cursor() as c:
    c.execute(DRIFT)
    drifted = len(c.fetchall())
check("ولا عقارَ منحرفٌ في القاعدة بعدها", drifted == 0, f"منحرف={drifted}")

conn.close()
print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
