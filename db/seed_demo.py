# -*- coding: utf-8 -*-
"""بذرةُ عرضٍ محلّية: إعلاناتٌ في كلِّ محافظةٍ وكلِّ مركزٍ في مصر.

    python3 db/seed_demo.py                # هدفٌ متفاوتٌ 1–3 لكل مركز
    python3 db/seed_demo.py --per-markaz 2 # عددٌ ثابتٌ لكل مركز

═══ ولمَ هذه موجودة ═══

قاعدةُ تطويرٍ طازجةٌ فيها إعلاناتٌ في محافظةٍ واحدة. وخريطةُ الرئيسية تُلوّن
المحافظةَ بعدد إعلاناتها، فتظهر ستٌّ وعشرون محافظةً باهتةً — **وتُقرأ معطوبةً
وهي صحيحة**. والفرقُ بين «لا بيانات» و«لا يعمل» لا يُرى بالعين.

═══ وتمرّ بالسلسلة كاملةً ═══

دليلُ ملكية ← مراجعةُ إنسان ← نشر. **ولا تُدرَج صفوفٌ منشورةٌ مباشرةً**:
قيودُ النشر (`listing_published_needs_proof` وأخواتها) هي ما يحرس المنتجَ
كلَّه، وبذرةٌ تقفز فوقها تُنتج قاعدةً لا يمكن أن تنشأ من الاستعمال — فتُخفي
أعطالاً في السلسلة بدل أن تكشفها.

═══ وتُعاد بلا ضرر ═══

لا تُدخل إلا الفرقَ بين الهدف وما في المركز الآن. فتشغيلُها مرتين لا يُضاعف،
وتشغيلُها بعد زيادة الهدف يُكمل.

═══ وهي للتطوير وحدَه ═══

تُنشئ حساباتٍ وهميةً وأسماءَ ملّاكٍ مُختلَقة، وتقف إن لم تكن القاعدةُ محليةً
صراحةً. ولا تُشغَّل على بياناتٍ حقيقيةٍ بحال.

الخدماتُ مطلوبةٌ قبلها: `catalog_listings` (8101) و`verification` (8102).
"""

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
import uuid

import psycopg2

# ── أنواعٌ من معجم القاعدة، بأسعارٍ ومساحاتٍ معقولة ─────────────────────────
#  (النوع، الغرض، السعر، المساحة، الوحدة، غرف، حمّامات، تشطيب، دور)
#  **وبعضُها بسماتٍ ناقصةٍ بقصد**: الأرضُ بلا غرفٍ ولا تشطيب، والواجهةُ تكتب
#  «غير متوفر» (MELK-0016). وبذرةٌ كلُّ صفوفها مكتملةٌ لا تُظهر ذلك السلوك.
KINDS = [
    ("apartment",     "sale", 1_250_000, 120, "sqm",    3, 2, "finished",      4),
    ("apartment",     "rent",      6_500,  95, "sqm",    2, 1, "semi_finished", 2),
    ("house",         "sale", 2_400_000, 180, "sqm",    4, 2, "finished",      None),
    ("villa",         "sale", 6_800_000, 340, "sqm",    5, 4, "finished",      None),
    ("apartment",     "sale",   870_000, 100, "sqm",    2, 1, "core_only",     3),
    ("shop",          "rent",      4_500,  45, "sqm", None, 1, None,           None),
    ("building_land", "sale",   950_000, 300, "sqm", None, None, None,         None),
    ("farm_land",     "sale", 3_200_000,   2, "feddan", None, None, None,      None),
]

NAMES = [
    "محمد ابراهيم علي حسن", "احمد سعيد محمود عبدالله", "مصطفى كامل رشاد سليم",
    "خالد عبدالرحمن فؤاد نصر", "ياسر منير سامي عطيه", "هشام لطفي زكي داود",
    "طارق صبحي عادل مرسي", "عمرو حسني فتحي شاكر", "وليد ممدوح انور بدوي",
    "ساميه عبدالعظيم راغب", "نجلاء فتحي سيد توفيق", "هدى مختار صلاح الدين",
]

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERIFY = f"http://127.0.0.1:{os.environ.get('VERIFY_PORT', '8102')}"


def dsn():
    return dict(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("POSTGRES_PASSWORD", ""),
    )


# **رمزُ الخدمة الداخلي.** نقاطُ المراجعة لم تعد مفتوحةً لمن أراد
# (تذكرة 11/04): تَلزم جلسةَ لوحةٍ صالحةً أو هذا الرمز. والبذرُ آلةٌ لا
# إنسان، فله الرمزُ لا جلسة.
INTERNAL = os.environ.get("VERIFICATION_INTERNAL_TOKEN", "")


def _headers(actor=None, json_body=False):
    h = {}
    if json_body:
        h["Content-Type"] = "application/json"
    if actor:
        h["X-App-User"] = actor
    if INTERNAL:
        h["X-Internal-Token"] = INTERNAL
    return h


def post(url, payload, actor=None):
    req = urllib.request.Request(
        url, data=json.dumps(payload).encode(), method="POST",
        headers=_headers(actor, json_body=True),
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {"error": e.code, "body": e.read().decode()[:220]}
    except urllib.error.URLError as e:
        return {"error": "unreachable", "body": str(e)}


def get(url, actor=None):
    req = urllib.request.Request(
        url, headers=_headers(actor))
    with urllib.request.urlopen(req, timeout=40) as r:
        return json.loads(r.read())


def target_for(area_id, fixed):
    """كم إعلاناً يُستهدف في هذا المركز.

    **ومتفاوتٌ بقصد**: خريطةٌ كلُّ مراكزها بلونٍ واحدٍ لا تُظهر أن اللونَ
    يحمل معنى، فلا تُختبر بها قراءةُ الخريطة أصلاً.
    """
    if fixed:
        return fixed
    return 1 + (sum(ord(c) for c in area_id) % 3)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-markaz", type=int, default=0,
                    help="عددٌ ثابتٌ لكل مركز. وبدونه 1–3 متفاوتاً.")
    args = ap.parse_args()

    cfg = dsn()
    if cfg["host"] not in ("127.0.0.1", "localhost", "::1"):
        sys.exit(f"ترفض البذرةُ قاعدةً غيرَ محلّية: {cfg['host']}")

    conn = psycopg2.connect(**cfg)
    conn.autocommit = True
    cur = conn.cursor()

    # ── كلُّ مركزٍ صالحٍ له إحداثيّات ─────────────────────────────────────────
    # **والدبّوسُ يُولَد داخل مضلّع مركزه لا قربَ نقطةِ اسمه.** كانت الإزاحةُ
    # ±0.022° (نحو ٢٫٤ كم) حول نقطة الاسم، فتعبر الحدَّ: فحصُ ٢٧ ديسمبر وجد ٤٣
    # إعلاناً **خارجَ مركزه** و٢١ في قريةٍ مجاورة من ٧٥٨. وMELK-0044 يجعل
    # الإسنادَ الجغرافيَّ شرطاً للنشر، **فبذرةٌ تُخالفه تُعلّم قارئَها أن الشرطَ
    # لا يُطبَّق**.
    #
    # و`ST_GeneratePoints` بثلاثة وسائط **حتميّةٌ ببذرتها**: نفسُ الدبابيس في
    # كل تشغيل، فلا تتغيّر لقطةُ العرض بلا سبب.
    #
    # **وعلى `geom_simple` لا `geom`**: الأولُ مُودَعٌ في الهجرات فيوجد بعد
    # `dev.sh apply` دائماً، والثاني يُحمَّل بسكربتٍ خارجيٍّ وليس في git — فبذرةٌ
    # تعتمد عليه تسقط على كل قاعدةٍ جديدة.
    cur.execute(
        "select id, parent_id, lat, lon, geom_simple is not null"
        " from catalog.admin_area"
        " where level = 2 and selectable and lat is not null and lon is not null"
        " order by id"
    )
    markazes = cur.fetchall()
    if not markazes:
        sys.exit("لا مراكزَ بإحداثيّات في القاعدة — شغّل db/apply.sh أولاً.")

    # ── وقُراه: الإعلانُ يُسنَد إلى قريةٍ في مركزه لا إلى المركز نفسِه ──────────
    #  فتظهر صفحاتُ القرى ومرشِّحُها بإعلاناتٍ حقيقية، والعدُّ يُجمَّع صعوداً إلى
    #  المركز والمحافظة (MELK-0038). والمركزُ بلا قرىً — قسمٌ حضريّ — يبقى هو العقدة.
    cur.execute(
        "select parent_id, id, lat, lon from catalog.admin_area"
        " where level = 3 and selectable and lat is not null and lon is not null"
        " order by parent_id, id"
    )
    villages = {}
    for parent_id, vid, vlat, vlon in cur.fetchall():
        villages.setdefault(parent_id, []).append((vid, vlat, vlon))

    # ── ما هو قائمٌ الآن، لتكون الإعادةُ بلا ضرر ──────────────────────────────
    #  **بكلِّ عقدةٍ في المسار لا بأوّلها**: الإعلانُ في قريةٍ أوّلُ مساره القريةُ،
    #  فعدُّه بـ`area_path[1]` كان يرى المركزَ فارغاً ويُضاعفه عند كل إعادة.
    cur.execute(
        "select node, count(*) from listings.listing, unnest(area_path) node"
        " where status = 'published' group by 1"
    )
    existing = {row[0]: row[1] for row in cur.fetchall()}

    # ═══ الاسمُ: أربعةُ أجزاءٍ أو واحد، **بحسب المخطط لا بحسب الفرع** ═══
    #
    # هجرةُ الاسم الرباعي (`identity/0003`) تُحوِّل `display_name` إلى عمودٍ
    # **مولَّد** كي لا يفترق عن أجزائه — فكتابتُه بعدها تُسقط البذرةَ بـ
    # `GeneratedAlways`. والهجرةُ في فرعٍ لم يُدمج بعد، **وقاعدةُ من جرّبه
    # مُطبَّقٌ عليها** وهي أسبقُ من المستودع.
    #
    # **فتُقرأ القاعدةُ ولا تُفترض.** والبديلُ أن تسقط البذرةُ عند كلِّ من
    # جرّب الفرعَ، برسالةٍ تتحدّث عن عمودٍ مولَّد لا عن سببها — وهي تسقط بعد
    # إدخالِ مراكزَ وعقارات، فتترك قاعدةً نصفَ مبذورة.
    cur.execute(
        "select count(*) from information_schema.columns"
        " where table_schema = 'identity' and table_name = 'app_user'"
        "   and column_name = 'given_name'"
    )
    quad_name = cur.fetchone()[0] > 0

    # والنقصُ يُكمَّل لا يُترك: الأعمدةُ الأربعة `not null`، واسمٌ من جزأين
    # يُسقط الصفَّ لا يُقصّره.
    FILLER = "محمد"

    def quad(name):
        parts = [p for p in name.split() if p][:4]
        while len(parts) < 4:
            parts.append(FILLER)
        return parts

    def account(name, **flags):
        uid = uuid.uuid4()
        phone = "+2011" + uuid.uuid4().hex[:7]
        admin, reviewer = flags.get("admin", False), flags.get("reviewer", False)
        if quad_name:
            cur.execute(
                "insert into identity.app_user (id, phone, given_name, father_name,"
                " grandfather_name, family_name, is_admin, is_reviewer, created_at)"
                " values (%s,%s,%s,%s,%s,%s,%s,%s, now())",
                (str(uid), phone, *quad(name), admin, reviewer),
            )
        else:
            cur.execute(
                "insert into identity.app_user (id, phone, display_name, is_admin,"
                " is_reviewer, created_at) values (%s,%s,%s,%s,%s, now())",
                (str(uid), phone, name, admin, reviewer),
            )
        return str(uid)

    # مراجِعٌ واحدٌ مسمّى (MELK-0002): يُنزع الوسمُ عمّن سبق كي لا يتعدّد.
    cur.execute("update identity.app_user set is_reviewer=false where is_reviewer")
    admin = account("مُدخِلُ العرض", admin=True)
    reviewer = account("مراجِعُ العرض", reviewer=True)

    # ── بناءُ الدفعة ─────────────────────────────────────────────────────────
    batch = []
    names = {}          # اسمُ المالك بمعرّفه: يلزم الدليلَ لاحقاً، ويجب أن
    govs = set()        # يكون هو الاسمَ نفسَه الذي أُدخل به لا اشتقاقاً ثانياً.
    for area_id, parent_id, lat, lon, has_shape in markazes:
        want = target_for(area_id, args.per_markaz) - existing.get(area_id, 0)
        if want <= 0:
            continue
        govs.add(parent_id)

        for i in range(want):
            kind, purpose, price, size, unit, rooms, baths, fin, floor = \
                KINDS[(sum(ord(c) for c in area_id) + i) % len(KINDS)]
            # قريةٌ مختلفةٌ لكلِّ إعلانٍ في المركز ما أمكن.
            own = villages.get(area_id)
            if own:
                node, nlat, nlon = own[(sum(ord(c) for c in area_id) + i * 7) % len(own)]
            else:
                node, nlat, nlon = area_id, lat, lon
            # **والدبوسُ داخل مضلّع القرية لا عند نقطة وسمها**: نقطةُ الوسم مع
            # إزاحةٍ كانت تقع خارج القرية في نحو إعلانٍ من كل عشرين — فيُرجع
            # `area_at_point` قريةً غيرَ المُسنَدة، ويصير الإعلانُ قصّتين. والبذرةُ
            # ثابتةٌ بالعقدة ورقمِ الإعلان، فالإعادةُ تُعطي الموضعَ نفسَه.
            cur.execute(
                "select public.st_y(g), public.st_x(g) from ("
                " select (public.st_dump(public.st_generatepoints("
                "   coalesce(geom, geom_simple), 1, %s))).geom g"
                " from catalog.admin_area where id = %s"
                "   and coalesce(geom, geom_simple) is not null) s",
                ((sum(ord(c) for c in node) * 31 + i) % 1_000_000 + 1, node),
            )
            inside = cur.fetchone()
            jlat, jlon = (inside if inside else (float(nlat), float(nlon)))
            name = NAMES[(len(batch) + i) % len(NAMES)]
            batch.append({
                "owner_id": account(name), "area_id": node, "type": kind,
                "purpose": purpose, "price": price + i * 35_000,
                "area": size + (i * 5 if unit == "sqm" else 0), "area_unit": unit,
                "lat": round(jlat, 5), "lon": round(jlon, 5),
                "rooms": rooms, "bathrooms": baths, "finishing": fin, "floor": floor,
            })
            names[batch[-1]["owner_id"]] = name

    if not batch:
        print("كلُّ مركزٍ بلغ هدفَه — لا جديد.")
        return

    logs = os.path.join(ROOT, "logs")
    os.makedirs(logs, exist_ok=True)
    batch_file = os.path.join(logs, "seed-batch.json")
    with open(batch_file, "w", encoding="utf-8") as fh:
        json.dump(batch, fh, ensure_ascii=False)

    print(f"مراكز: {len(markazes)} · محافظات تُمَسّ: {len(govs)} · "
          f"إعلاناتٌ ستُدخل: {len(batch)}")

    # ── الإدخال: عمليةٌ واحدة ────────────────────────────────────────────────
    env = dict(os.environ,
               PYTHONPATH=os.path.join(ROOT, "services"),
               DJANGO_SECRET_KEY=os.environ.get("DJANGO_SECRET_KEY", "devsecret"))
    r = subprocess.run(
        [sys.executable,
         os.path.join(ROOT, "services", "catalog_listings", "manage.py"),
         "seed_listings", "--admin-id", admin, "--batch", batch_file],
        # **بترميزٍ صريح**: النصُّ عربيّ، وويندوز يقرأ مخرجَ العملية بترميز
        # الطرفية (cp1252) فيسقط خيطُ القراءة ويضيع سطرُ «أُدخل: …» كلُّه.
        env=dict(env, PYTHONIOENCODING="utf-8"), capture_output=True,
        encoding="utf-8", errors="replace",
    )
    print((r.stdout or "").strip() or (r.stderr or "").strip()[:600])
    if r.returncode != 0:
        sys.exit("سقط الإدخال.")

    # ── الدليل: لكلِّ عقارٍ أُدخل الآن ───────────────────────────────────────
    owners = tuple(row["owner_id"] for row in batch)
    cur.execute(
        "select l.owner_id, l.property_id from listings.listing l"
        " where l.owner_id in %s and l.status = 'draft'", (owners,))
    pairs = cur.fetchall()

    sent = 0
    for owner_id, property_id in pairs:
        res = post(f"{VERIFY}/internal/evidence", {
            "lister_id": owner_id, "lister_name": names.get(owner_id, "مالك"),
            "property_id": str(property_id),
            "primary_doc_kind": "registered_deed"}, actor=owner_id)
        if isinstance(res, dict) and res.get("error") == "unreachable":
            sys.exit(f"خدمةُ verification لا تستجيب على {VERIFY} — شغّلها أولاً.")
        sent += 1
    print(f"أدلّةٌ أُرسلت: {sent}")

    # ── المراجعة: الموافقةُ على كل ما في الطابور، صفحةً صفحة ─────────────────
    decided = 0
    for _ in range(200):                      # سقفٌ يمنع دوراناً لا ينتهي
        queue = get(f"{VERIFY}/review/queue", actor=reviewer)
        items = queue.get("items") or []
        if not items:
            break
        for item in items:
            post(f"{VERIFY}/review/evidence/{item['evidence_id']}/decide",
                 {"decision": "approve",
                  "rule_note": "سندٌ مسجّل والعدّادُ باسم المالك — القاعدةُ العامة."},
                 actor=reviewer)
            decided += 1
    print(f"قُبلت: {decided}")

    # ── النشر ────────────────────────────────────────────────────────────────
    #  **لا أمرَ نشرٍ في الشفرة بعد**: التحصيلُ يقع عند النشر لا قبله
    #  (MELK-0010)، وبوّابةُ الدفع قرارٌ معلَّق. فالنشرُ هنا تحديثٌ مباشر — وهو
    #  ما يفعله `test_publish_path.py` نفسُه.
    #
    #  **والقيودُ هي الحارس، لا هذا السطر**: `listing_published_needs_proof`
    #  و`listing_published_has_projection` و`listing_published_has_area` ترفض
    #  أيَّ صفٍّ يُنشَر بلا دليلٍ مقبولٍ أو إسقاطٍ أو عقدةِ مكان.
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
                    where a.level = 1 and exists (
                      select 1 from listings.listing l
                       where l.status = 'published' and a.id = any(l.area_path))""")
    gov_count = cur.fetchone()[0]
    cur.execute("""select count(distinct a.id) from catalog.admin_area a
                    where a.level = 2 and exists (
                      select 1 from listings.listing l
                       where l.status = 'published' and a.id = any(l.area_path))""")
    markaz_count = cur.fetchone()[0]
    print(f"\nمنشور: {total} إعلاناً · محافظات: {gov_count} · مراكز: {markaz_count}")


if __name__ == "__main__":
    main()
