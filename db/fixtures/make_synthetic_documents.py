"""مستنداتٌ مخلَّقةٌ لتشغيل مسار التحقق — **وليست محاكاةَ ورقةٍ رسمية**.

قرارُ مالك المنتج (٢٨ ديسمبر ٢٠٢٦): يُتعامَل بمستنداتٍ مخلَّقةٍ لإتمام سير العمل،
إذ لا مستندَ حقيقيٌّ يدخل المنظومة بعد.

**وما تُنتجه هذه الأداةُ ورقةُ اختبارٍ تقول عن نفسها ذلك**: وسمٌ مائلٌ على وجهها،
وعنوانٌ يصرّح، وأسماءٌ مُختلَقة، ورقمٌ باطلٌ بالبناء (أصفارٌ كلُّه). **ولا تُحاكي
تصميمَ بطاقةِ الرقم القومي ولا سندِ ملكيةٍ مصريٍّ** — لا شعارَ ولا ترويسةَ جهةٍ ولا
ترتيبَ حقولها. المقصودُ تمريرُ خطِّ المعالجة، لا ورقةٌ تُشبه ورقة.

**ولمَ SVG**: لا `Pillow` ولا `cairo` في بيئة المشروع، والـSVG نصٌّ صِرفٌ يُولَّد
بالمكتبة القياسية وحدَها ويُعرَض في أيِّ متصفّح — فلوحةُ المراجعة تفتحه كما هو.

    python db/fixtures/make_synthetic_documents.py --out .devstore/fixtures

تُكتب أربعةُ أنواعٍ بأسماءٍ تُطابق `document_kind`.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path

# أسماءٌ مُختلَقةٌ لا تخصّ أحداً، وأرقامٌ باطلةٌ بالبناء.
PEOPLE = [
    ("محمود علي عبد الرحمن حسن", "00000000000001"),
    ("سعاد إبراهيم محمد سليم", "00000000000002"),
    ("كريم فتحي عبد اللطيف زكي", "00000000000003"),
]

KINDS = ("national_id_front", "national_id_back", "ownership_proof", "liveness_frame")

BANNER = "نموذجُ اختبار — ليس مستنداً حقيقياً"


def _rows(kind, name, nid, ref):
    """حقولٌ مُعنوَنةٌ صراحةً. **لا ترتيبَ يحاكي ورقةً بعينها.**"""
    if kind == "national_id_front":
        return [("الاسم (مُختلَق)", name), ("الرقم (باطلٌ بالبناء)", nid),
                ("نوع النموذج", "وجهُ بطاقةٍ — اختبار")]
    if kind == "national_id_back":
        return [("الاسم (مُختلَق)", name), ("نوع النموذج", "ظهرُ بطاقةٍ — اختبار"),
                ("ملاحظة", "لا بياناتِ جهةٍ ولا شعار")]
    if kind == "ownership_proof":
        return [("اسمُ المالك (مُختلَق)", name), ("مرجعُ النموذج", ref),
                ("نوعُ المستند", "سندُ ملكيةٍ — نموذجُ اختبار"),
                ("ملاحظة", "لا ترويسةَ جهةٍ ولا توقيعَ ولا خاتم")]
    return [("الاسم (مُختلَق)", name), ("نوع النموذج", "لقطةُ تحقُّقٍ حيّ — اختبار"),
            ("ملاحظة", "لا صورةَ وجهٍ لأحد")]


def render(kind, name, nid, ref):
    rows = _rows(kind, name, nid, ref)
    lines = []
    for i, (k, v) in enumerate(rows):
        y = 250 + i * 54
        lines.append(
            f'<text x="760" y="{y}" class="k">{html.escape(k)}</text>'
            f'<text x="520" y="{y}" class="v">{html.escape(v)}</text>'
        )
    body = "\n  ".join(lines)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="800" height="520"
     viewBox="0 0 800 520" direction="rtl">
  <style>
    text {{ font-family: "Noto Naskh Arabic","Segoe UI",sans-serif; }}
    .k {{ font-size: 19px; fill: #4b5563; text-anchor: end; }}
    .v {{ font-size: 21px; fill: #111827; font-weight: 600; text-anchor: end; }}
    .hd {{ font-size: 25px; fill: #430d4c; font-weight: 700; text-anchor: middle; }}
    .sub {{ font-size: 16px; fill: #6e157a; text-anchor: middle; }}
    .mark {{ font-size: 46px; fill: #6e157a; opacity: .17; font-weight: 700;
             text-anchor: middle; }}
    .ft {{ font-size: 14px; fill: #6b7280; text-anchor: middle; }}
  </style>
  <rect width="800" height="520" fill="#ffffff"/>
  <rect x="14" y="14" width="772" height="492" fill="none" stroke="#6e157a"
        stroke-width="3" stroke-dasharray="12 7"/>
  <text x="400" y="86" class="hd">{html.escape(BANNER)}</text>
  <text x="400" y="118" class="sub">مُولَّدٌ لتشغيل مسار التحقق في بيئة التطوير</text>
  <line x1="60" y1="150" x2="740" y2="150" stroke="#e5e7eb" stroke-width="2"/>
  {body}
  <g transform="rotate(-24 400 330)">
    <text x="400" y="330" class="mark">{html.escape(BANNER)}</text>
  </g>
  <text x="400" y="486" class="ft">لا قيمةَ إثباتيةَ له · لا يُقدَّم إلى أيِّ جهة · بياناتُه مُختلَقة</text>
</svg>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=".devstore/fixtures")
    ap.add_argument("--people", type=int, default=len(PEOPLE))
    a = ap.parse_args()

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = []
    for idx, (name, nid) in enumerate(PEOPLE[: a.people]):
        ref = f"TEST-REF-{idx + 1:04d}"
        for kind in KINDS:
            svg = render(kind, name, nid, ref).encode("utf-8")
            path = out / f"{idx + 1:02d}-{kind}.svg"
            path.write_bytes(svg)
            manifest.append({
                "person": name,
                "kind": kind,
                "path": str(path),
                "content_hash": hashlib.sha256(svg).hexdigest(),
                "byte_size": len(svg),
            })
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"كُتب {len(manifest)} نموذجاً في {out}")
    print("وكلٌّ منها موسومٌ على وجهه بأنه نموذجُ اختبار.")


if __name__ == "__main__":
    main()
