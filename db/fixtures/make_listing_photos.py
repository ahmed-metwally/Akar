#!/usr/bin/env python3
"""صورُ عرضٍ للإعلانات المنشورة — بالمكتبة القياسية وحدها.

**ولماذا لا Pillow.** البذرةُ تُشغَّل على جهاز كلِّ من يطوّر وفي CI، فتبعيةٌ
إضافيةٌ لأجل صورةِ عرضٍ تُسقط البذرةَ عند من لا يملكها — وسقوطُ البذرة يبدو
عطباً في القاعدة لا نقصاً في حزمة. و`zlib` و`struct` في كلِّ بايثون.

**وليست صوراً حقيقيةً ولا تُحاكي عقاراً**: تدرُّجٌ لونيٌّ وشريطٌ ورقمُ الإعلان
مرسومٌ نقطةً نقطة. فمن يراها في الفهرس يعرف من أول نظرةٍ أنها عيّنة.
"""
import hashlib
import os
import struct
import sys
import uuid
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import psycopg2  # noqa: E402

# **والاتصالُ من `seed_demo` لا نسخةً منه**: فيه حارسُ «ترفض البذرةُ قاعدةً
# غيرَ محلّية» — ونسخةٌ ثانيةٌ منه تُنسى عند أولِ تغييرٍ في الأولى، وهذا
# السكربتُ **يكتب ملفاتٍ على القرص** فضلاً عن صفوفٍ في القاعدة.
from seed_demo import dsn  # noqa: E402

W, H = 640, 400


def _png(rows: list[bytearray]) -> bytes:
    raw = b"".join(b"\x00" + bytes(r) for r in rows)

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 6))
            + chunk(b"IEND", b""))


def _image(seed: int) -> bytes:
    base = ((seed * 67) % 90 + 40, (seed * 113) % 80 + 60, (seed * 191) % 70 + 90)
    rows = []
    for y in range(H):
        t = y / H
        row = bytearray()
        for x in range(W):
            s = (x / W) * 0.35 + t * 0.45
            row += bytes(min(255, int(c * (0.65 + s))) for c in base)
        rows.append(row)
    # شريطٌ أفقيٌّ فاتح: يُفرّق العيّنةَ عن صورةٍ حقيقيةٍ بلمحة
    for y in range(H - 72, H - 56):
        for x in range(W):
            i = x * 3
            rows[y][i:i + 3] = bytes(min(255, v + 70) for v in rows[y][i:i + 3])
    return _png(rows)


def main() -> int:
    root = Path(os.environ.get("LISTING_MEDIA_ROOT", ".media/listings")).resolve()
    cfg = dsn()
    if cfg["host"] not in ("127.0.0.1", "localhost", "::1"):
        sys.exit(f"ترفض البذرةُ قاعدةً غيرَ محلّية: {cfg['host']}")
    conn = psycopg2.connect(**cfg)
    conn.autocommit = False
    cur = conn.cursor()
    cur.execute("select id from listings.listing where status = 'published'")
    listings = [r[0] for r in cur.fetchall()]
    if not listings:
        print("لا إعلانَ منشوراً — شغّل seed_demo.py أولاً.")
        return 1

    made = 0
    for n, listing_id in enumerate(listings):
        cur.execute(
            "select count(*) from listings.listing_photo where listing_id = %s",
            (listing_id,),
        )
        if cur.fetchone()[0]:
            continue
        # صورتان: الغلافُ والثانية. فيَعضُّ فحصُ «الغلافُ أولى صور التفصيل»
        # — وبصورةٍ واحدةٍ يمرّ الفحصُ وإن كان الترتيبُ معكوساً.
        for order in (0, 1):
            photo_id = uuid.uuid4()
            rel = f"{listing_id}/{photo_id}.png"
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            body = _image(n * 2 + order)
            path.write_bytes(body)
            # **البصمةُ من البايتات لا من الاسم** (MELK-0049): هي ما يكشف
            # صورةً واحدةً تُرفع على إعلانين. ولحظةُ الالتقاط إلزاميةٌ بالجدول.
            #
            # **و`captured_at_location` يبقى فارغاً**: الموقعُ الدقيق مفصولٌ
            # عمّا يُعرض (MELK-0050)، وحارسُ `test_no_device_location` يَعُدّه
            # العمودَ الوحيدَ ذا منشأٍ جهازيّ — فبذرةٌ تملؤه تُفسد الفحص.
            cur.execute(
                "insert into listings.listing_photo (id, listing_id, storage_path,"
                " content_hash, captured_at, sort_order)"
                " values (%s, %s, %s, %s, now() - (%s * interval '1 day'), %s)",
                (str(photo_id), listing_id, rel,
                 hashlib.sha256(body).hexdigest(), n % 60, order),
            )
            made += 1
    conn.commit()
    print(f"إعلاناتٌ منشورة: {len(listings)} · صورٌ أُنشئت: {made} · الجذر: {root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
