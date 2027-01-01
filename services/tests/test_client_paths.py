"""مسارُ العميل يطابق مسارَ الجارة — وإلا 404 تُقرأ 503.

**لماذا هذا الملفُّ موجود**: ثلاثةُ أعطابٍ من هذا النوع كانت نافذةً معاً على
`main` في ٢٩ ديسمبر، **ولا واحدٌ منها يظهر في اختبار**:

1. `gateway` ينادي `/internal/accounts/<id>/status` في **كلِّ طلبٍ مُصادَق**،
   و`identity` **لا تُعلن المسارَ أصلاً** — فكلُّ طلبٍ مُصادَقٍ كان يرجع 503.
2. ومسارا التسجيل كانا بلا بادئة `internal/`، و`identity` تُركِّب مساراتِها
   تحتها — فالتسجيلُ كلُّه 404.
3. **والبديلُ في `test_gateway` كان يُجيب المسارَ الصحيح** — فأخفى أن المنظرَ
   الحقيقيَّ غيرُ مكتوب. والطقمُ أخضرُ والمنصةُ لا تُدخِل أحداً.

**والأعطابُ الثلاثةُ سقطت بعدُ** مع هوية Keycloak (#274)، **والحارسُ باقٍ**: هو ما
يمنع عودتَها — فكلُّ عميلٍ جديدٍ يُقاس على جارته نصّاً قبل أن يُنادى.

**فالحارسُ هنا لا يُنادي شيئاً**: يقرأ ما يطلبه العميلُ نصّاً، وما تُعلنه الجارةُ
نصّاً، ويطابق بينهما. **ولا بديلَ يستطيع أن يُخفي عنه شيئاً** لأنه لا يمرّ
بالشبكة أصلاً — وهو عينُ «أداةُ القياس تحتاج حارساً كما يحتاجه المقيس».
"""
import ast
import io
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
CLIENTS = os.path.join(ROOT, "gateway", "clients")

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def literal_paths(source: str) -> list[str]:
    """كلُّ نصٍّ حرفيٍّ يبدأ بـ`/` في الوحدة — عدا وثائقَ التعريف.

    و`ast` لا `regex`: المسارُ قد يكون `f"..."` بأقواسٍ داخلها اقتباسٌ وأقواس،
    وقد يقع على سطرٍ غيرِ سطرِ النداء — **وكلاهما واقعٌ في هذه الوحدات**.
    """
    tree = ast.parse(source)
    # **أجزاءُ `f"..."` تُستبعَد**: `ast.walk` يزور `JoinedStr` ثم يزور كلَّ
    # `Constant` بداخلها على حدة — فيُحسَب `f"/internal/accounts/{x}/status"`
    # ثلاثَ مرات: قالباً صحيحاً، و«/internal/accounts/» و«/status» كسرتين لا
    # معنى لهما. **وهذا عطبُ الحارسِ نفسِه، أمسكه الحارسُ في أول جولة.**
    inner = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.JoinedStr):
            for v in node.values:
                inner.add(id(v))

    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            doc = ast.get_docstring(node, clean=False)
            if doc is not None and node.body:
                first = node.body[0]
                if isinstance(first, ast.Expr):
                    docstrings.add(id(first.value))

    found = []
    for node in ast.walk(tree):
        if id(node) in docstrings or id(node) in inner:
            continue
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value.startswith("/"):
                found.append(node.value)
        elif isinstance(node, ast.JoinedStr):
            parts = []
            for v in node.values:
                if isinstance(v, ast.Constant) and isinstance(v.value, str):
                    parts.append(v.value)
                else:
                    parts.append("{}")
            template = "".join(parts)
            if template.startswith("/"):
                found.append(template)
    return found


def declared_routes(service: str) -> list[str]:
    """ما تُعلنه `api/urls.py` للخدمة، مُسبَّقاً بما تُركَّب تحته في `config/urls.py`."""
    api = io.open(os.path.join(ROOT, service, "api", "urls.py"), encoding="utf-8").read()
    cfg = io.open(os.path.join(ROOT, service, "config", "urls.py"), encoding="utf-8").read()
    mounts = re.findall(r'path\(\s*["\']([^"\']*)["\']\s*,\s*include', cfg)
    prefix = mounts[0] if mounts else ""
    routes = re.findall(r'path\(\s*["\']([^"\']*)["\']\s*,\s*(?!include)', api)
    return ["/" + prefix + r for r in routes]


def to_regex(route: str) -> str:
    out, i = "", 0
    for m in re.finditer(r"<([a-z]+):([A-Za-z_][A-Za-z_0-9]*)>", route):
        out += re.escape(route[i:m.start()])
        kind = m.group(1)
        out += {"uuid": r"[0-9a-fA-F-]{36}", "int": r"[0-9]+"}.get(kind, r"[^/]+")
        i = m.end()
    return "^" + out + re.escape(route[i:]) + "$"


SAMPLES = ["00000000-0000-4000-8000-000000000000", "1", "sample"]

# اسمُ ملفِّ العميل هو اسمُ مجلَّدِ الخدمة في هذا المستودع — **لجاراتنا وحدَها**.
# **وليس كلُّ عميلٍ جارةً**: `keycloak.py` يخاطب مزوِّدَ هويةٍ خارجياً، ومساراتُه
# مساراتُه هو لا `/internal/` — **ولا `urls.py` له في هذا المستودع أصلاً**.
# فالقاعدتان أدناه تسريان على ما نملك، والخارجيُّ يُعلَن ويُترك.
for fname in sorted(os.listdir(CLIENTS)):
    if not fname.endswith(".py") or fname == "__init__.py":
        continue
    service = fname[:-3]
    if not os.path.isfile(os.path.join(ROOT, service, "api", "urls.py")):
        print(f"  SKIP  {service}: مزوِّدٌ خارجيٌّ لا جارةٌ في هذا المستودع")
        continue
    src = io.open(os.path.join(CLIENTS, fname), encoding="utf-8").read()
    paths = literal_paths(src)
    check(f"{service}: العميلُ يطلب مساراً واحداً على الأقل", bool(paths))

    # (أ) **البادئةُ شرط**: كلُّ خدمةٍ تُركِّب مساراتِها تحت `internal/`، ومسارٌ
    # بغيرها يصل الجارةَ فلا تعرفه — وهو عطبُ التسجيل بعينه.
    for p in paths:
        check(f"{service}: «{p}» تحت /internal/", p.startswith("/internal/"), "— بلا بادئة")

    routes = declared_routes(service)
    patterns = [re.compile(to_regex(r)) for r in routes]
    for p in paths:
        if not p.startswith("/internal/"):
            continue
        bare = p.split("?", 1)[0]
        candidates = [bare.replace("{}", s) for s in SAMPLES] if "{}" in bare else [bare]
        hit = any(pat.fullmatch(c) for c in candidates for pat in patterns)
        check(f"{service}: «{bare}» تُعلنها الجارة", hit,
              f"— المُعلَن: {routes}")

print(f"\n  {ok} pass · {fail} fail")
raise SystemExit(1 if fail else 0)
