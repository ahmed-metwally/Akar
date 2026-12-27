"""القرار ونقلُه — **في موضعٍ واحدٍ لسطحَي الاستعمال**.

يُستعمل من سطحين: نقطةُ `review/evidence/<id>/decide` البرمجية، ولوحةُ المراجعة.
وكانا نسختين: اللوحةُ تختم `mark_projected` بلا نداءٍ على `listings` أصلاً — أي
قرارُ قبولٍ لا يُنشر إعلاناً، وختمٌ يقول إنه نُشر. فجُمعا هنا، لأن نسختين من
ترتيبٍ حسّاسٍ تنحرفان، والانحرافُ لا يَظهر إلا في إعلانٍ لم يُنشر.

**والترتيب: القرارُ ثم النقل** (MELK-0010). الحفظُ يقع في القاعدة أولاً، ثم
يُنقل إلى `listings`. ولو انعكسا لنُشر إعلانٌ عن قرارٍ قد يسقط حفظُه. وعلى هذا
الترتيب أسوأُ ما يقع تأخُّرُ نشرٍ تستدركه حلقةُ `project_decisions`.
"""
import logging

from _shared.db_identity import db_identity
from _shared.service_client import DownstreamError

from . import review
from .listings_client import record_ownership_proof

log = logging.getLogger(__name__)

NOT_PROJECTED = (
    "القرارُ محفوظ، ونقلُه إلى الإعلانات لم يصل بعد. تُعيد حلقةُ الاستدراك المحاولة."
)


def apply(evidence_id, decision, rule_note, rejection_note, actor):
    """يحفظ القرار ثم ينقله. يُرجع (row, projected, published, detail).

    `projected` ثلاثيّ: `None` حين لا نقلَ مطلوباً أصلاً (رفضٌ أو تحويل)،
    و`False` حين سقط النداء، و`True` حين وصل. و**سقوطُ النقل ليس سقوطَ القرار**:
    القرارُ محفوظٌ والمراجِعُ انتهى.

    ويرفع ما ترفعه دالّةُ القاعدة كما هو: نصُّها يسمّي الشرطَ الذي سقط، و«قرارٌ
    غير مقبول» لا يقول للمراجِع ما يُصلحه.
    """
    with db_identity(actor, "verification"):
        row = review.decide(evidence_id, decision, rule_note, rejection_note)

    if row["status"] != "approved":
        return row, None, [], None

    try:
        result = record_ownership_proof(
            row["lister_id"], row["property_id"], row["id"]
        )
    except DownstreamError as exc:
        log.warning("نقلُ القرار %s لم يصل: %s", row["id"], exc)
        return row, False, [], NOT_PROJECTED

    with db_identity(actor, "verification"):
        review.mark_projected(row["id"])
    return row, True, result.get("published", []), None
