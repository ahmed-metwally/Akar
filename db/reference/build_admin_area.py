"""يُولِّد هجرةَ شجرة مصر الإدارية من بيانات Open Admin Data (CC-BY-4.0)."""
import json, re, sys, unicodedata

R = "/home/claude/open-admin-data/egypt-administrative-divisions/data/"
OUT = sys.argv[1]

LEVELS = [("all-governorate.json", 1), ("all-district.json", 2), ("all-shiyakha.json", 3)]

def slugify(text, fallback):
    t = unicodedata.normalize("NFKD", str(text or ""))
    t = "".join(ch for ch in t if not unicodedata.combining(ch))
    t = t.replace("'", "").replace("’", "")
    t = re.sub(r"[^A-Za-z0-9]+", "-", t).strip("-").lower()
    t = re.sub(r"-{2,}", "-", t)
    return t or fallback.lower()

def clean(text):
    return re.sub(r"\s+", " ", str(text or "").replace("\xa0", " ")).strip()

rows, seen_slug = [], {}
for filename, level in LEVELS:
    for item in json.load(open(R + filename, encoding="utf-8")):
        ident = item["id"]
        parent = (item.get("parent") or {}).get("id")
        name_ar = clean(item["name"]["local"])
        name_en = clean(item["name"].get("en")) or ident
        slug = slugify(name_en, ident)
        # **الفرادةُ داخل الأب لا في الشجرة كلِّها**: «الرياض» قريةٌ في أبوكبير
        # وقريةٌ في غيره، ولا تعارضَ — المسارُ يفصلهما. والتكرارُ داخل الأب
        # الواحد يأخذ لاحقةً من المعرّف كي يبقى الرابطُ ثابتاً.
        key = (parent, slug)
        if key in seen_slug:
            slug = f"{slug}-{ident.lower()}"
        seen_slug[(parent, slug)] = ident
        geo = item.get("geo") or {}
        rows.append((ident, level, parent, name_ar, name_en, slug,
                     geo.get("lat"), geo.get("lon")))

def lit(v):
    if v is None or v == "":
        return "null"
    return "'" + str(v).replace("'", "''") + "'"

with open(OUT, "w", encoding="utf-8") as f:
    f.write("""-- 0010_admin_area_seed.sql — شجرةُ مصر الإدارية، بياناتٍ لا كوداً
--
-- **مُولَّدٌ، فلا يُحرَّر بيد.** المصدرُ Open Admin Data بترخيص CC-BY-4.0:
-- https://github.com/open-admin-data/egypt-administrative-divisions
-- والمولِّدُ في `db/reference/build_admin_area.py`، وإعادةُ توليده تُعيد هذا
-- الملف حرفاً بحرف.
--
-- {n_g} محافظة · {n_d} مركزاً وقسماً · {n_s} قريةً وشياخة.
--
-- **ولا توابعَ ولا عزباً بعد** (المستوى الرابع): لا مجموعةَ بياناتٍ مفتوحةٍ
-- موثوقةٍ تحملها، ومصدرُها قوائمُ الجهاز المركزي للتعبئة والإحصاء. والعمودُ
-- `level` يقبل 4، والجدولُ يقبلها بلا هجرةٍ ثانية حين تُوجد.

begin;

""".format(n_g=sum(1 for r in rows if r[1] == 1),
           n_d=sum(1 for r in rows if r[1] == 2),
           n_s=sum(1 for r in rows if r[1] == 3)))
    for level in (1, 2, 3):
        batch = [r for r in rows if r[1] == level]
        f.write(f"-- المستوى {level}: {len(batch)} عقدة\n")
        for i in range(0, len(batch), 400):
            chunk = batch[i:i + 400]
            f.write("insert into catalog.admin_area"
                    " (id, level, parent_id, name_ar, name_en, slug, lat, lon) values\n")
            f.write(",\n".join(
                "  (%s, %d, %s, %s, %s, %s, %s, %s)" % (
                    lit(r[0]), r[1], lit(r[2]), lit(r[3]), lit(r[4]), lit(r[5]),
                    lit(r[6]) or "null", lit(r[7]) or "null")
                for r in chunk))
            f.write("\non conflict (id) do nothing;\n\n")
    f.write("commit;\n")

print(f"rows={len(rows)}  →  {OUT}")
