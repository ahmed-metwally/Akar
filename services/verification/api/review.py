"""طابورُ المراجعة وقرارُه.

**الطابورُ بأقدم تقديم** (قصة 73): فلا يتأخر أحدٌ بلا سبب، ولا يختار المراجِعُ
السهلَ ويترك الصعب. وهذا ليس تفصيلَ عرض: هو العدلُ في منتجٍ عنقُه شخصٌ واحد.

**والقرارُ يمرّ بدالّة القاعدة وحدَها.** هذه الوحدةُ تُجهِّز وتندي ولا تكتب
الحالة: `0002` سحب `update` عن دور الخدمة، فلو كُتب هنا `status = 'approved'`
لرفضته القاعدةُ — وهذا هو المقصود.
"""

from django.conf import settings
from django.db import connection

from .models import EvidenceEvent, OwnershipEvidence

OPEN_STATES = ("pending", "escalated")

DOC_LABEL = {
    "registered_deed": "سندٌ مسجّل",
    "validity_judgment": "حكمُ صحةٍ ونفاذ أو صحةِ توقيع",
    "inheritance_deed": "إعلامُ وراثة",
    "unregistered_contract": "عقدٌ عرفي",
    "property_poa": "توكيلٌ رسميٌّ خاصٌّ بالعقار",
}

METER_LABEL = {"electricity": "كهرباء", "gas": "غاز", "water": "مياه"}

RELATION_LABEL = {
    "self": "باسم المُعلِن نفسِه",
    "father": "باسم الأب",
    "mother": "باسم الأم",
    "brother": "باسم الأخ",
    "son": "باسم الابن",
    "principal": "باسم الموكِّل",
}

# **و`unresolved` ليست عطباً** (`name_match`): سلسلةُ اسم الأم لا تُنقل مع
# العدّاد في مصر، فعدمُ الحسم هو الحالُ الغالب لا الاستثناء. والتسميةُ تقول ذلك
# ولا تُقرأ حكماً (MELK-0019: لا طبقاتِ ثقة).
NAME_MATCH_LABEL = {"matched": "مطابق", "unresolved": "غيرُ محسوم"}

STATUS_LABEL = {
    "pending": "في المراجعة",
    "escalated": "محوَّلة",
    "approved": "مقبول",
    "rejected": "مرفوض",
}


def _view(row):
    """ما يُعرض للمراجِع. **ولا مُعرِّفاتٍ خامٍ وحدَها**: الشاشةُ تُقرأ بالعين،
    و`unresolved` بلا سببٍ مكتوبٍ تعني أن المراجِع يعيد عملَ الآلة."""
    return {
        "evidence_id": str(row.id),
        "lister_id": str(row.lister_id),
        "property_id": str(row.property_id),
        "primary_doc_kind": row.primary_doc_kind,
        "primary_doc_label": DOC_LABEL.get(row.primary_doc_kind, row.primary_doc_kind),
        "meter_exempt": row.meter_exempt,
        "meter_exempt_reason": row.meter_exempt_reason,
        "meter_kind": row.meter_kind,
        "meter_kind_label": METER_LABEL.get(row.meter_kind or ""),
        "meter_holder_name": row.meter_holder_name,
        "meter_relation": row.meter_relation,
        "meter_relation_label": RELATION_LABEL.get(row.meter_relation or ""),
        "name_match_result": row.name_match_result,
        "name_match_label": NAME_MATCH_LABEL.get(row.name_match_result or ""),
        "name_match_basis": row.name_match_basis,
        "status": row.status,
        "status_label": STATUS_LABEL.get(row.status, row.status),
        "reviewer_rule_note": row.reviewer_rule_note,
        "rejection_note": row.rejection_note,
        "reviewed_at": row.reviewed_at.isoformat() if row.reviewed_at else None,
        "submitted_at": row.submitted_at.isoformat() if row.submitted_at else None,
    }


def queue(page=1, size=None):
    """الطابور: أقدمُ تقديمٍ أولاً، ومعه طولُه وأقدمُ ما فيه.

    **وطولُه مخرَجٌ لا زينة** (قصة 72): هو محرِّكُ قرارِ الفحص الآلي المؤجَّل —
    حين يتجاوز ما يراجعه شخصٌ واحدٌ في يومه، يُعاد النظر (MELK-0006).
    """
    size = size or settings.REVIEW_QUEUE_PAGE_SIZE
    try:
        number = max(1, int(page))
    except (TypeError, ValueError):
        number = 1

    rows = OwnershipEvidence.objects.filter(status__in=OPEN_STATES).order_by(
        "submitted_at", "id"
    )
    total = rows.count()
    start = (number - 1) * size
    window = list(rows[start : start + size + 1])
    has_next = len(window) > size
    window = window[:size]

    oldest = rows.first()
    return {
        "page": number,
        "page_size": size,
        "total": total,
        "has_next": has_next,
        "oldest_submitted_at": oldest.submitted_at.isoformat() if oldest else None,
        "items": [_view(r) for r in window],
    }


def detail(evidence_id):
    row = OwnershipEvidence.objects.filter(id=evidence_id).first()
    if row is None:
        return None
    view = _view(row)
    view["events"] = [
        {
            "type": e.type,
            "occurred_at": e.occurred_at.isoformat(),
            "payload": e.payload,
        }
        for e in EvidenceEvent.objects.filter(evidence_id=row.id).order_by("occurred_at")
    ]
    return view


def rule_notes(doc_kind=None, relation=None, limit=50):
    """القاعداتُ المكتوبة سابقاً (قصتا 82 و83).

    **وهي الأصلُ الذي يُبنى من حِمل المراجِع**: بغيرها يحكم حكمين مختلفين على
    نوع مستندٍ واحد، وبعد خمسين إعلاناً لا تُستخرج منها مصفوفةُ أدلة.
    """
    rows = OwnershipEvidence.objects.filter(status__in=("approved", "rejected"))
    if doc_kind:
        rows = rows.filter(primary_doc_kind=doc_kind)
    if relation:
        rows = rows.filter(meter_relation=relation)
    rows = rows.order_by("-reviewed_at")[:limit]
    return [
        {
            "evidence_id": str(r.id),
            "status": r.status,
            "primary_doc_kind": r.primary_doc_kind,
            "primary_doc_label": DOC_LABEL.get(r.primary_doc_kind, r.primary_doc_kind),
            "meter_relation": r.meter_relation,
            "meter_relation_label": RELATION_LABEL.get(r.meter_relation or ""),
            "rule_note": r.reviewer_rule_note,
            "reviewed_at": r.reviewed_at.isoformat() if r.reviewed_at else None,
        }
        for r in rows
    ]


def decide(evidence_id, decision, rule_note, rejection_note=None):
    """ينادي دالّةَ القاعدة. وهي التي تحكم، لا هذا السطر.

    ترجع الصفَّ بعد القرار. وكلُّ رفضٍ — غيرُ المراجِع، قاعدةٌ فارغة، إثباتٌ
    محكومٌ فيه — يأتي من القاعدة بنصٍّ يسمّي السبب.
    """
    with connection.cursor() as cur:
        # **`select * from f(...)` لا `select (f(...)).*`.** الثانيةُ تُنادي
        # الدالّةَ **مرةً لكل عمودٍ في مخرجها** — وهو سلوكُ Postgres الموثَّق في
        # توسيع المركَّبات، لا عطبٌ هنا. فالقرارُ يقع في النداء الأول ثم يصطدم
        # النداءُ الثاني بحارسه «هذا الإثباتُ مَحكومٌ فيه بالفعل»، فيرجع خطأً
        # عن عمليةٍ **نجحت**. أمسكه أولُ تشغيلٍ كامل للسلسلة.
        cur.execute(
            "select * from verification.decide_evidence(%s, %s, %s, %s)",
            [str(evidence_id), decision, rule_note, rejection_note],
        )
        columns = [c.name for c in cur.description]
        row = cur.fetchone()
    return dict(zip(columns, row))


def mark_projected(evidence_id):
    with connection.cursor() as cur:
        cur.execute("select verification.mark_projected(%s)", [str(evidence_id)])


def unprojected(limit=100):
    """المقبولُ الذي لم يصل `listings` بعد — حلقةُ الاستدراك تمرّ عليه.

    **ووجودُ هذه القائمة هو ما يجعل الـ saga صحيحة**: القرارُ يُحفظ أولاً ثم
    يُنقل، فسقوطُ الشبكة بين الخطوتين يؤخّر النشرَ ولا يُضيّع القرار.
    """
    return list(
        OwnershipEvidence.objects.filter(status="approved", projected_at__isnull=True)
        .order_by("reviewed_at")[:limit]
    )
