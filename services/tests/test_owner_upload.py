"""مسارُ رفع المالك: الهويةُ من الرمز، والنقطةُ الداخليةُ داخلية.

المرجع: تذكرة #244 · `db/verification/migrations/0009_document_consent_grant.sql`.

**ولا خادمَ ولا قاعدةَ يلزمان هنا.** ما يُفحص عقدٌ ونصُّ كود: الحدودُ التي لو
انزلقت لم يسقط شيءٌ بصوت. والفحصُ على القاعدة الحيّة في `test_document_path.py`.
"""
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

GW_VIEWS = (ROOT / "services/gateway/api/views.py").read_text(encoding="utf-8")
GW_SET = (ROOT / "services/gateway/config/settings.py").read_text(encoding="utf-8")
VC = (ROOT / "services/gateway/clients/verification.py").read_text(encoding="utf-8")
UPLOAD = (
    ROOT / "services/verification/api/document_upload.py"
).read_text(encoding="utf-8")
AUTH = (
    ROOT / "services/verification/api/reviewer_auth.py"
).read_text(encoding="utf-8")
MIG = (
    ROOT / "db/verification/migrations/0009_document_consent_grant.sql"
).read_text(encoding="utf-8")
MINT = (
    ROOT / "services/identity/api/management/commands/mint_dev_token.py"
).read_text(encoding="utf-8")
CONTRACT = yaml.safe_load((ROOT / "contracts/openapi.yaml").read_text(encoding="utf-8"))

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


view = GW_VIEWS.split("class EvidenceDocumentView")[1]

# ═══════════ ١ · الهويةُ من الرمز لا من الجسم ═══════════
#
# **هذا أثقلُ حدٍّ في النقطة**: `owner_id` يُقرأ من جسمٍ يرسله المتصفّح يعني
# رفعَ مستندٍ باسم غيره — ولا يسقط بذلك شيءٌ بصوت.
check("البوّابةُ تأخذ المالكَ من الجلسة", "request.user.account_id" in view)
check(
    "ولا تقرأ owner_id من الطلب",
    not re.search(r'(data|request\.data|validated_data)\[?[\'"]owner_id', view),
)
check("والنقطةُ مُصادَقة", "IsAuthenticated" in view and "SessionTokenAuthentication" in view)

# ═══════════ ٢ · والنقطةُ الخلفيةُ داخليةٌ لا للمراجِع ═══════════
#
# قبولُ جلسةِ لوحةٍ هنا يجعل المراجِعَ يرفع مستنداً **باسم مالكٍ آخر**.
check("رفعُ المستند خلف الرمز الداخلي وحدَه", "IsInternal" in UPLOAD)
check("ولا يقبل جلسةَ لوحة", "IsReviewerOrInternal" not in UPLOAD)
check("و IsInternal لا تقبل إلا الرمز", "internal_token_ok(request)" in AUTH.split("class IsInternal")[1])
check("والبوّابةُ تُمرِّر الرمزَ في كل نداء", "X-Internal-Token" in VC)
check(
    "ولا قيمةَ افتراضيةَ للرمز في الكود",
    'VERIFICATION_INTERNAL_TOKEN", ""' in GW_SET,
)

# ═══════════ ٣ · السقفُ قيمةٌ مضبوطةٌ ويُفحص قبل القراءة ═══════════
check("سقفُ البوّابة قيمةٌ مضبوطة", "GATEWAY_DOCUMENT_MAX_BYTES" in GW_SET)
check("وسقفُ الخدمة قيمةٌ مضبوطة", "DOCUMENT_MAX_BYTES" in UPLOAD)
size_at = view.index("upload.size")
read_at = view.index("upload.read()")
check("والحجمُ يُفحص قبل قراءة البايتات", size_at < read_at)
check(
    "وسقفُ الخدمة على البايتات بعد الفكّ لا على طول النصّ",
    "len(blob) > settings.DOCUMENT_MAX_BYTES" in UPLOAD,
)
check("وأنواعُ المحتوى قائمةٌ مغلقة", "DOCUMENT_CONTENT_TYPES" in UPLOAD)

# ═══════════ ٤ · والترتيب: موافقةٌ ثم سجلٌّ ثم تخزين ═══════════
#
# منحُ الموافقة بعد التخزين يترك ملفاً على القرص بلا صفٍّ يُشير إليه.
# **ويُقاس على جسم الدالّة لا على الملفّ**: الشرحُ في أعلاه يذكر
# `store_verification_document` قبل الكود، فقياسُ الملفِّ كلِّه يقيس نصَّ شرحٍ.
body = UPLOAD.split("def post(self, request):")[1]
i_consent = body.index("grant_document_retention_consent")
i_open = body.index("open_identity_verification")
i_store = body.index("store_verification_document")
check("الموافقةُ قبل فتح السجلّ وقبل التخزين", i_consent < i_open < i_store)

# ═══════════ ٥ · ودالّتا الهجرة ═══════════
check("منحُ الموافقة صالحٌ لإعادة النداء", "on conflict (user_id, kind, policy_version) do nothing" in MIG)
check("والموافقةُ واقعةٌ تُسجَّل", "consent.granted" in MIG)
check("وفتحُ السجلّ يرفض بصمةً فارغة", "بصمةُ المستند لازمةٌ" in MIG)
check(
    "والدالّتان مسحوبتان عن public",
    MIG.count("revoke execute on function") == 2,
)
check(
    "ولا تُمنحان لدور التطبيق العام",
    "to akar_app" not in MIG,
)

# ═══════════ ٦ · والعقدُ يُعلن ما يقع ═══════════
path = CONTRACT.get("paths", {}).get("/api/v1/evidence/documents", {})
check("العقدُ يُعلن النقطة", bool(path), list(CONTRACT.get("paths", {}))[:3])
post = path.get("post", {})
check("ويُعلن أنها مُصادَقة", post.get("security") == [{"sessionToken": []}], post.get("security"))
check("ويُعلن 413 للملفّ الكبير", "413" in post.get("responses", {}))
check("ويُعلن 415 للنوع غير المقبول", "415" in post.get("responses", {}))
check(
    "والجسمُ multipart لا json",
    "multipart/form-data" in post.get("requestBody", {}).get("content", {}),
)
# **ولا يُعاد تسميةُ نوعٍ مُعدَّدٍ قائم**: فرقٌ في العقد يمسّ نقطةً لم تتغيّر.
schemas = CONTRACT.get("components", {}).get("schemas", {})
check("و KindEnum القديمُ باقٍ باسمه", "KindEnum" in schemas, [s for s in schemas if "Kind" in s])

# ═══════════ ٧ · ورمزُ التطوير لا يعمل في الإنتاج ═══════════
check("أمرُ الرمز يرفض خارج DEBUG", "if not settings.DEBUG" in MINT)
check("ويقول إنه ليس تسجيلَ دخول", "وليس تسجيلَ دخول" in MINT)

print(f"\n{ok} PASS · {fail} FAIL")
sys.exit(1 if fail else 0)
