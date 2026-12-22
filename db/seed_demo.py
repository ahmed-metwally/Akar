# -*- coding: utf-8 -*-
"""بذرةُ عرضٍ محلّية: إعلاناتٌ موزَّعةٌ على محافظات مصر.

    python3 db/seed_demo.py

═══ ولمَ هذه موجودة ═══

قاعدةُ تطويرٍ طازجةٌ فيها سبعةُ إعلاناتٍ في محافظتين. وخريطةُ الرئيسية تُلوّن
المحافظةَ بعدد إعلاناتها، فتظهر خمسٌ وعشرون محافظةً باهتةً — **وتُقرأ معطوبةً
وهي صحيحة**. والفرقُ بين «لا بيانات» و«لا يعمل» لا يُرى بالعين، فالبذرةُ
تُغني عن السؤال.

═══ وتمرّ بالسلسلة كاملةً ═══

دليلُ ملكية ← مراجعةُ إنسان ← نشر. **ولا تُدرَج صفوفٌ منشورةٌ
مباشرةً في الجدول**: قيودُ النشر (`listing_published_needs_proof` وأخواتها)
هي ما يحرس المنتجَ كلَّه، وبذرةٌ تقفز فوقها تُنتج قاعدةً لا يمكن أن تنشأ من
الاستعمال — فتُخفي أعطالاً في السلسلة بدل أن تكشفها.

═══ وهي للتطوير وحدَه ═══

تُنشئ حساباتٍ وهميةً وأسماءَ ملّاكٍ مُختلَقة، وتقف إن لم تكن القاعدةُ محليةً
صراحةً. ولا تُشغَّل على بياناتٍ حقيقيةٍ بحال.

الخدماتُ مطلوبةٌ قبلها: `catalog_listings` و`verification` — انظر `dev.ps1`.
"""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

import psycopg2

# ── أين تُبذَر وكم ───────────────────────────────────────────────────────────
#  الأعدادُ متفاوتةٌ بقصد: خريطةٌ كلُّ محافظاتها بلونٍ واحدٍ لا تُظهر أن اللونَ
#  يحمل معنى. والترتيبُ يحاكي ثِقَلَ السوق المصريِّ تقريباً، ولا يدّعي دقّة.
SPREAD = [
    ("EG001", 9), ("EG014", 7), ("EG002", 5), ("EG007", 4), ("EG006", 3),
    ("EG008", 3), ("EG010", 2), ("EG012", 2), ("EG013", 2), ("EG018", 2),
    ("EG011", 1), ("EG015", 1), ("EG016", 1), ("EG017", 1), ("EG019", 1),
    ("EG020", 1), ("EG021", 1), ("EG022", 1), ("EG023", 1), ("EG003", 1),
    ("EG004", 1), ("EG005", 1), ("EG009", 1), ("EG027", 1),
]

KINDS = [
    ("apartment", "sale", 1_250_000, 120, 3, 2, "finished", 4),
    ("apartment", "rent", 6_500, 95, 2, 1, "semi_finished", 2),
    ("house", "sale", 2_400_000, 180, 4, 2, "finished", 0),
    ("villa", "sale", 6_800_000, 340, 5, 4, "finished", 0),
    ("apartment", "sale", 870_000, 100, 2, 1, "core_only", 3),
    ("land", "sale", 1_900_000, 250, 0, 0, "core_only", 0),
]

NAMES = [
    "محمد ابراهيم علي حسن", "احمد سعيد محمود عبدالله", "مصطفى كامل رشاد سليم",
    "خالد عبدالرحمن فؤاد نصر", "ياسر منير سامي عطيه", "هشام لطفي زكي داود",
    "طارق صبحي عادل مرسي", "عمرو حسني فتحي شاكر", "وليد ممدوح انور بدوي",
]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATALOG = f"http://127.0.0.1:{os.environ.get('CATALOG_PORT', '8101')}"
VERIFY = f"http://127.0.0.1:{os.environ.get('VERIFY_PORT', '8102')}"


def dsn():
    return dict(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("POSTGRES_PASSWORD", ""),
    )


def post(url, payload, actor=None):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json",
                 **({"X-App-User": actor} if actor else {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "body": e.read().decode()[:220]}


def main():
    cfg = dsn()
    if cfg["host"] not in ("127.0.0.1", "localhost", "::1"):
        sys.exit(f"ترفض البذرةُ قاعدةً غيرَ محلّية: {cfg['host']}")

    conn = psycopg2.connect(**cfg)
    conn.autocommit = True
    cur = conn.cursor()

    def account(name, **flags):
        uid = uuid.uuid4()
        cur.execute(
            "insert into app_user (id, phone, display_name, is_admin, is_reviewer,"
            " created_at) values (%s,%s,%s,%s,%s, now())",
            (str(uid), "+2011" + uuid.uuid4().hex[:7], name,
             flags.get("admin", False), flags.get("reviewer", False)),
        )
        return str(uid)

    # مراجِعٌ واحدٌ مسمّى (MELK-0002): يُنزع الوسمُ عمّن سبق كي لا يتعدّد.
    cur.execute("update app_user set is_reviewer=false where is_reviewer")
    admin = account("مُدخِلُ العرض", admin=True)
    reviewer = account("مراجِعُ العرض", reviewer=True)

    env = dict(
        os.environ,
        PYTHONPATH=os.path.join(ROOT, "services"),
        DJANGO_SECRET_KEY=os.environ.get("DJANGO_SECRET_KEY", "devsecret"),
    )

    made = 0
    for gov, count in SPREAD:
        # مراكزُ المحافظة الصالحةُ للاختيار ولها إحداثيّات.
        cur.execute(
            "select id, lat, lon from catalog.admin_area"
            " where parent_id=%s and selectable and lat is not null"
            " order by id limit %s", (gov, max(count, 1)),
        )
        markazes = cur.fetchall()
        if not markazes:
            print(f"{gov}: لا مركزَ صالحاً — تُخطّى"); continue

        for i in range(count):
            area_id, lat, lon = markazes[i % len(markazes)]
            kind, purpose, price, size, rooms, baths, fin, floor = KINDS[i % len(KINDS)]
            # إزاحةٌ صغيرةٌ كي لا تتراكب الدوائرُ على الخريطة في المركز الواحد.
            jlat = float(lat) + (i % 5 - 2) * 0.012
            jlon = float(lon) + (i % 3 - 1) * 0.014
            name = NAMES[(made + i) % len(NAMES)]
            owner = account(name)

            r = subprocess.run(
                [sys.executable, os.path.join(ROOT, "services", "catalog_listings", "manage.py"),
                 "enter_listing", "--admin-id", admin, "--owner-id", owner,
                 "--area-id", area_id, "--type", kind, "--purpose", purpose,
                 "--price", str(price + i * 25_000), "--area", str(size + i * 5),
                 "--area-unit", "sqm", "--lon", f"{jlon:.5f}", "--lat", f"{jlat:.5f}",
                 "--rooms", str(rooms), "--bathrooms", str(baths),
                 "--finishing", fin, "--floor", str(floor)],
                env=env, capture_output=True, text=True,
            )
            if "رقمُ" not in (r.stdout + r.stderr):
                print(f"{area_id}: ✗ {(r.stdout + r.stderr).strip()[:140]}"); continue

            cur.execute("select property_id from listings.listing where owner_id=%s", (owner,))
            pid = cur.fetchone()[0]

            post(f"{VERIFY}/internal/evidence", {
                "lister_id": owner, "lister_name": name, "property_id": str(pid),
                "primary_doc_kind": "registered_deed",
                "meter_kind": "electricity", "meter_holder_name": name,
                "meter_relation": "self"}, actor=owner)
            made += 1
        print(f"{gov}: {count}")

    # ── المراجعة: الموافقةُ تنشر ─────────────────────────────────────────────
    req = urllib.request.Request(f"{VERIFY}/review/queue", headers={"X-App-User": reviewer})
    with urllib.request.urlopen(req, timeout=30) as r:
        queue = json.loads(r.read())
    for item in queue["items"]:
        post(f"{VERIFY}/review/evidence/{item['evidence_id']}/decide",
             {"decision": "approve",
              "rule_note": "سندٌ مسجّل والعدّادُ باسم المالك — القاعدةُ العامة."},
             actor=reviewer)

    # ── النشر ────────────────────────────────────────────────────────────────
    #  **لا أمرَ نشرٍ في الشفرة بعد**: التحصيلُ يقع عند النشر لا قبله
    #  (MELK-0010)، وبوّابةُ الدفع قرارٌ معلَّق. فالنشرُ هنا تحديثٌ مباشر — وهو
    #  ما يفعله `test_publish_path.py` نفسُه.
    #
    #  **والقيودُ هي الحارس، لا هذا السطر**: `listing_published_needs_proof`
    #  و`listing_published_has_projection` و`listing_published_has_area` ترفض
    #  أيَّ صفٍّ يُنشَر بلا دليلٍ مقبولٍ أو إسقاطٍ أو عقدةِ مكان. فبذرةٌ تَنشر
    #  بالتحديث لا تتخطّى الحراسة: تمرّ منها.
    cur.execute("""
        update listings.listing l
           set status = 'published', published_at = coalesce(published_at, now())
         where l.status = 'draft'
           and exists (select 1 from verification.ownership_evidence e
                        where e.property_id = l.property_id and e.status = 'approved')
    """)
    print(f"نُشر الآن: {cur.rowcount}")

    cur.execute("select count(*) from listings.listing where status='published'")
    total = cur.fetchone()[0]
    cur.execute("""select count(distinct a.id) from catalog.admin_area a
                    where a.level=1 and exists (
                      select 1 from listings.listing l
                       where l.status='published' and l.area_path[1] like a.id || '%')""")
    print(f"\nمنشور: {total} إعلاناً، أُدخل منها الآن {made}.")


if __name__ == "__main__":
    main()
