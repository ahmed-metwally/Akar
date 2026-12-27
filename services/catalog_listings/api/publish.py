"""النشر: من قرارِ المراجعة إلى إعلانٍ يراه الباحث.

**هذه هي الحلقةُ التي كانت مقطوعة.** `ownership_proven` و`public_listing_count`
كان لهما قيدٌ وسياسةٌ ولا شيءَ يضبطهما — فكلُّ إعلانٍ ظهر في التجارب ظهر بيدٍ
كتبت في القاعدة. والعمودان ليسا تفصيلين: الأولُ بوابةُ MELK-0004، والثاني
الإسقاطُ الذي تقوم عليه قراءةُ العقار (MELK-0022).

═══ الترتيبُ شرط، لا تفصيلُ تنفيذ ═══

ثلاثُ كتاباتٍ على اتصالين بدورين، ولا معاملةَ واحدةَ تجمعها (MELK-0022):

1. **الإسقاطُ على `catalog` أولاً**: `public_listing_count`.
2. ثم إسقاطُ القرار على `listings`: `ownership_proven`.
3. ثم النشر.

ولو انعكس الأولُ والثالث، وُجدت نافذةٌ يكون فيها الإعلانُ منشوراً وعقارُه غيرَ
مقروء — فيخرج في الخلاصة **ببطاقةٍ بلا مركزٍ ولا نوعٍ ولا مساحة**، لأن
`property_read` تشترط `public_listing_count > 0`. وبهذا الترتيب أسوأُ ما يقع
عدٌّ زائدٌ لعقارٍ لم يُنشر إعلانُه بعد — ولا يُسرّب شيئاً، لأن الخلاصةَ تبدأ من
الإعلانات لا من العقارات. وحلقةُ `reconcile_listing_counts` تُصحِّحه.
"""

from django.db import connections

from _shared.db_identity import db_identity

from .models import Listing, Property

PUBLISHED = "published"


def _published_count(property_id):
    """يُحسب على اتصال `listings`، لأن العدَّ عن الإعلانات لا عن العقار."""
    return Listing.objects.filter(property_id=property_id, status=PUBLISHED).count()


def _set_count(property_id, count):
    with connections["default"].cursor() as cur:
        cur.execute(
            "select catalog.set_public_listing_count(%s, %s)",
            [str(property_id), int(count)],
        )


def _record_proof(listing_id, decision_id):
    with connections["listings"].cursor() as cur:
        cur.execute(
            "select listings.record_ownership_proof(%s, %s)",
            [str(listing_id), str(decision_id)],
        )


def _publish(listing_id):
    with connections["listings"].cursor() as cur:
        # كما في `verification.review.decide`: `(f(...)).*` تُنادي الدالّةَ
        # مرةً لكل عمود، فتنشر ثم تصطدم بحارسها.
        cur.execute("select * from listings.publish_listing(%s)", [str(listing_id)])
        columns = [c.name for c in cur.description]
        return dict(zip(columns, cur.fetchone()))


def publishable(lister_id, property_id):
    """إعلاناتُ هذا الزوج التي ينقصها القرارُ وحدَه.

    **والموقوفُ إدارياً مُستثنى**: الإيقافُ إجراءٌ ضد انتحال، وإعادةُ نشره
    بقرار إثباتٍ جديد تُبطله (قصة 108).
    """
    return list(
        Listing.objects.filter(
            owner_id=lister_id, property_id=property_id
        ).exclude(status__in=(PUBLISHED, "suspended"))
    )


def apply_ownership_proof(admin_id, lister_id, property_id, decision_id):
    """ينقل قرارَ المراجعة إلى الإعلانات وينشرها. ويرجع ما جرى.

    **وهو إيدمبوتنت**: نداءٌ ثانٍ بنفس القرار لا يُعيد النشر ولا يُخطئ —
    `publish_listing` ترجع المنشورَ كما هو، وحلقاتُ الاستدراك تُعيد الإرسالَ
    بطبعها.
    """
    published, already = [], []

    with db_identity(admin_id, "catalog_listings", aliases=["listings"]):
        targets = publishable(lister_id, property_id)
        settled = list(
            Listing.objects.filter(
                owner_id=lister_id, property_id=property_id, status=PUBLISHED
            ).values_list("id", flat=True)
        )
    already = [str(i) for i in settled]

    if not targets:
        # لا إعلانَ ينتظر. والقرارُ يبقى مُطبَّقاً: عقارٌ قُبل إثباتُه ولم
        # يُنشأ له إعلانٌ بعد حالةٌ صحيحة، لا عطب.
        return {"published": [], "already_published": already}

    # ١ · الإسقاطُ على `catalog` أولاً — انظر صدرَ الملف.
    with db_identity(admin_id, "catalog_listings", aliases=["listings"]):
        expected = _published_count(property_id) + len(targets)
    with db_identity(admin_id, "catalog_listings", aliases=["default"]):
        _set_count(property_id, expected)

    # ٢ و٣ · القرارُ ثم النشر، لكل إعلانٍ على حدة.
    for listing in targets:
        with db_identity(admin_id, "catalog_listings", aliases=["listings"]):
            _record_proof(listing.id, decision_id)
            row = _publish(listing.id)
        published.append({"listing_id": str(listing.id),
                          "reference": row.get("reference")})

    # ٤ · وتصحيحُ العدّ على ما وقع فعلاً: خطوةٌ سقطت في الوسط تترك عدّاً زائداً.
    with db_identity(admin_id, "catalog_listings", aliases=["listings"]):
        actual = _published_count(property_id)
    with db_identity(admin_id, "catalog_listings", aliases=["default"]):
        _set_count(property_id, actual)

    return {"published": published, "already_published": already}


def reconcile_counts(admin_id, limit=500):
    """يُصحِّح الإسقاطَ حيث انحرف عن الإعلانات.

    **وحلقةُ الاستدراك ليست ترفاً**: الكتابتان على اتصالين، فبينهما نافذةٌ
    تسقط فيها الشبكة. وبغير هذا يبقى عقارٌ بعدٍّ خاطئ إلى الأبد ولا شيءَ يقول.

    **والمدخلان اثنان لا واحد.** كانت القائمةُ تُبنى من صفوف `listing` وحدها،
    فعقارٌ عدُّه غيرُ صفرٍ **وليس له صفُّ إعلانٍ واحد** لا يدخلها أصلاً: لا
    يُزار، ولا يُصحَّح، **والأمرُ يطبع «الإسقاطُ مطابق: لا تصحيح»**. وهو مقروءٌ
    طوال ذلك في القائمة العامة بشرط `public_listing_count > 0` ولا إعلانَ خلفه
    — وهي بعينها الحالةُ التي يسمّيها هذا الملفُّ خطراً: «عدٌّ زائدٌ يُبقيه
    مقروءاً بلا إعلان». **ورُصدت على قاعدةٍ حقيقية في ٢٧ ديسمبر ٢٠٢٦**، لا
    افتراضاً: عقارٌ مخزَّنُه ١ ومنشورُه ٠ وإعلاناتُه ٠.

    فالعقاراتُ المدَّعى عدُّها تدخل من جهة `catalog`، والإعلاناتُ من جهتها —
    **والاتحادُ هو ما يُستدرَك**.
    """
    with db_identity(admin_id, "catalog_listings", aliases=["default"]):
        claimed = [
            str(pid) for pid in Property.objects
            .filter(public_listing_count__gt=0)
            .values_list("id", flat=True)[:limit]
        ]

    with db_identity(admin_id, "catalog_listings", aliases=["listings"]):
        counts = {}
        for pid in Listing.objects.values_list("property_id", flat=True).distinct()[:limit]:
            counts[str(pid)] = Listing.objects.filter(
                property_id=pid, status=PUBLISHED
            ).count()
        # **ولا يُفترض صفرٌ لغائبٍ عن القائمة أعلاه**: `limit` يقطعها، فغيابُ
        # معرّفٍ منها قد يعني أنه خلفَ القطع لا أنه بلا إعلان. فيُسأل عنه.
        for pid in claimed:
            if pid not in counts:
                counts[pid] = Listing.objects.filter(
                    property_id=pid, status=PUBLISHED
                ).count()

    fixed = []
    with db_identity(admin_id, "catalog_listings", aliases=["default"]):
        stored = {
            str(p.id): p.public_listing_count
            for p in Property.objects.filter(id__in=list(counts))
        }
        for pid, n in counts.items():
            if pid in stored and stored[pid] != n:
                _set_count(pid, n)
                fixed.append({"property_id": pid, "was": stored[pid], "now": n})
    return fixed
