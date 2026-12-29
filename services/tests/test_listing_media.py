"""بايتاتُ صور الإعلانات: ما يُرجَع، وما لا يُرجَع (تذكرة 255)."""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
import sys  # noqa: E402
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "catalog_listings"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
django.setup()

from pathlib import Path  # noqa: E402

from _shared.db_identity import db_identity  # noqa: E402
from catalog_listings.api import media, read  # noqa: E402
import psycopg2  # noqa: E402

# **والتعديلُ باتصالٍ مخوَّل، لا بـ`ListingPhoto.objects.update` تحت هوية
# القارئ المجهول.** ذاك لا يملك `update` على الجدول، فالتعديلُ لا يقع ولا
# يرفع خطأً — فيقرأ الفحصُ الصفَّ الأصليَّ ويُعلن النجاحَ على حارسٍ لم يُجرَّب.
# وقع هذا هنا فعلاً: الفحصان مرّا حمراوين لأن الصفَّ لم يتغيّر.
def _admin():
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "127.0.0.1"),
        port=int(os.environ.get("DB_PORT", "5433")),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get("MIGRATION_DB_PASSWORD")
        or os.environ["POSTGRES_PASSWORD"],
    )


def _set_path(photo_id, value):
    with _admin() as conn, conn.cursor() as cur:
        cur.execute("update listings.listing_photo set storage_path = %s where id = %s",
                    (value, photo_id))
        changed = cur.rowcount
    assert changed == 1, f"لم يتغيّر الصف ({changed}) — الفحصُ سيكون عبثياً"


def _get_path(photo_id):
    with _admin() as conn, conn.cursor() as cur:
        cur.execute("select storage_path from listings.listing_photo where id = %s",
                    (photo_id,))
        return cur.fetchone()[0]

ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {detail}")


NOWHERE = "00000000-0000-0000-0000-000000000000"

# **والطقمُ يملك عيّنتَه**: CI يُطبّق الهجرات ثم يُشغّل الطقمَ بلا `seed_demo`،
# فملفٌّ ينتظر بذرةً يمرّ على جهاز المطوّر ويسقط هناك — وهو أسوأُ صنفِ حمرةٍ:
# يظهر بعد الدفع لا قبله.
PNG = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
       + bytes.fromhex("0000000100000001080200000090776653")
       + b"\x00\x00\x00\nIDATx\x9cc\xf8\x0f\x00\x01\x01\x01\x00"
       + bytes.fromhex("1b5f6c33") + b"\x00\x00\x00\x00IEND"
       + bytes.fromhex("ae426082"))


def _ensure_photo():
    """إعلانٌ منشورٌ له صورةٌ على القرص وصفٌّ في القاعدة — يُصنع إن لم يوجد."""
    with _admin() as conn, conn.cursor() as cur:
        cur.execute("select id from listings.listing where status = 'published' limit 1")
        row = cur.fetchone()
        if row is None:
            return None
        listing_id = row[0]
        cur.execute("select id, storage_path from listings.listing_photo"
                    " where listing_id = %s order by sort_order limit 1", (listing_id,))
        have = cur.fetchone()
        if have is None:
            cur.execute(
                "insert into listings.listing_photo (id, listing_id, storage_path,"
                " content_hash, captured_at, sort_order)"
                " values (gen_random_uuid(), %s, 'probe.png', 'probe', now(), 0)"
                " returning id, storage_path", (listing_id,))
            have = cur.fetchone()
    path = media.media_root() / have[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.is_file():
        path.write_bytes(PNG)
    return {"listing_id": str(listing_id), "cover_photo": str(have[0])}


print("=== 1. الصورةُ تخرج بنوعها ===")
item = _ensure_photo()
covered = [item] if item else []
check("ثمّة إعلانٌ منشورٌ له غلافٌ على القرص، فما يلي ليس عبثياً", bool(covered),
      "لا إعلانَ منشوراً في القاعدة")

if covered:
    with db_identity():
        got = media.photo_bytes(item["listing_id"], item["cover_photo"])
    check("والبايتاتُ تخرج بنوعٍ من القائمة المغلقة",
          got is not None and got[0] in set(media.TYPES.values()),
          f"got={got and got[0]}")
    check("وهي صورةٌ فعلاً لا صفرُ بايت", got is not None and len(got[1]) > 64,
          f"len={got and len(got[1])}")

    print("\n=== 2. ولا تخرج لمن لا يملك معرّفَها ===")
    with db_identity():
        check("معرّفُ صورةٍ لا وجودَ له", media.photo_bytes(item["listing_id"], NOWHERE) is None)
        # **ولا يكفي معرّفُ الصورة وحده**: لولا شرطُ الإعلان لصار المعرّفُ
        # المسرَّبُ مفتاحاً يعمل من أيِّ مسار.
        check("ومعرّفٌ صحيحٌ تحت إعلانٍ آخر",
              media.photo_bytes(NOWHERE, item["cover_photo"]) is None)

    print("\n=== 3. وصفٌّ يشير خارجَ المخزن لا يُقرأ ===")
    # `storage_path` قيمةٌ في القاعدة لا ثابتٌ في الشفرة. فلو صار فيها تسلّقٌ
    # — بعطبٍ في الكتابة أو بحقن — قرأ المسارُ ما خارج الجذر.
    root = media.media_root()
    outside = root.parent / "خارج-المخزن.png"
    outside.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 64)
    kept = _get_path(item["cover_photo"])
    _set_path(item["cover_photo"], f"../{outside.name}")
    with db_identity():
        climbed = media.photo_bytes(item["listing_id"], item["cover_photo"])
    _set_path(item["cover_photo"], kept)
    outside.unlink(missing_ok=True)
    check("التسلُّقُ بـ`..` لا يُقرأ", climbed is None, f"got={climbed and climbed[0]}")

    print("\n=== 4. والامتدادُ من قائمةٍ مغلقة ===")
    check("و`svg` ليست في القائمة — ملفُّها يحمل سكربتاً يُنفَّذ في أصل الصفحة",
          ".svg" not in media.TYPES, f"types={sorted(media.TYPES)}")
    svg_path = media.media_root() / (kept.rsplit(".", 1)[0] + ".svg")
    svg_path.write_bytes(b"<svg xmlns='http://www.w3.org/2000/svg'></svg>")
    _set_path(item["cover_photo"], kept.rsplit(".", 1)[0] + ".svg")
    with db_identity():
        as_svg = media.photo_bytes(item["listing_id"], item["cover_photo"])
    _set_path(item["cover_photo"], kept)
    svg_path.unlink(missing_ok=True)
    check("وصفٌّ بامتدادٍ خارجها لا يُخدَم", as_svg is None)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
