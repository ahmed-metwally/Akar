"""المهامُّ المجدولة ومستهلكو الأحداث: نقطتا نهايةٍ إداريتان — #74.

**صنفان من الشغل بلا مسار HTTP طبيعي، ولهما نفس الحل** (§ت-5): فيبقى لكل خدمةٍ
**حدُّ اختبارٍ واحد**، ويُختبر الاستهلاك من حيث يُختبر كلُّ شيءٍ آخر.

    POST /internal/admin/jobs/<name>        المهمةُ الدورية
    POST /internal/admin/events/<contract>  المستهلك، يقبل حِمل الحدث

**ولا سيمَ ثالث**: مَن أراد مهمةً جديدةً سجّلها في `JOBS`، ومَن أراد مستهلكاً
سجّله في `CONSUMERS` — ولا يفتح مساراً لنفسه.

═══ الضوابط ═══

**`require_identity()` في الأول** (MELK-0005 قرار 4): مسارٌ لا يمرّ بطبقة الهوية
يعمل بهويةٍ فارغة، فتُطابق كلُّ سياسةٍ لا شيء — **فيرجع `UPDATE 0` بهدوء** بدل
أن يفشل. والهدوءُ هنا أسوأُ من الخطأ، لأن مهمةً دوريةً صامتةً لا يراها أحد.

**ودورُ إدارة**: `app_is_admin()` على الاتصال نفسِه بعد ضبط الهوية. ولا يُقرأ
`identity.app_user` من هنا — الحدُّ يمنعه، وهو ممنوعٌ بقصد.

**و`as_of` اختيارية**: تغيب في الإنتاج فتكون `now()`. وبغيرها **لا تُختبر مهمةٌ
زمنيةٌ بغير انتظارٍ حقيقي**.

═══ وما ليس هنا بعد ═══

**`idempotency` والـ`outbox` شريحةٌ ثانية**، وكلتاهما تحتاج جدولاً: مفتاحُ
الإبطال **من معرّف الحدث لا من وقت الوصول**، فلا بدّ من سجلِّ ما استُهلك. ولم
يُؤخذ رقمُ هجرةٍ لها بعد، لأن ترقيمَ `catalog` متصادمٌ بين `main` وفرعٍ قائم،
وأخذُ رقمٍ قبل حسمه يصنع تصادماً تاسعاً (#161). **فالمستهلكُ هنا غيرُ محميٍّ من
إعادة التسليم**، وهذا مكتوبٌ لا مسكوتٌ عنه.
"""
from django.conf import settings
from django.db import connections
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import IdentityNotSet, db_identity, require_identity


class NotAdmin(Exception):
    """الهويةُ مضبوطةٌ ولكنها ليست إدارة."""


class UnknownSellerType(Exception):
    """قيمةُ `seller_type` خارجَ ما يعرفه هذا المستهلك."""


class SilentNoop(Exception):
    """كتابةٌ نوى الشغلُ أن يُجريها فلم تمسّ صفاً.

    **وهذا الاستثناءُ هو جوهرُ #74 لا تفصيلٌ فيه.** المهمةُ الدوريةُ تجري بهوية
    الإدارة، وسياسةُ `property_write` تحصر الكتابةَ في
    `owner_id = app_current_user()` أو إداريٍّ **أدخل الصفَّ بنفسه**. فالمصالحةُ
    تُحدِّث صفوفَ غيرها، **فترجع `UPDATE 0`** — والمهمةُ تبدو ناجحةً وهي لم تمسّ
    شيئاً، وهو بعينه ما يحذّر منه MELK-0005 قرار 4.

    فلا يكفي `require_identity()` في الأول: الهويةُ مضبوطةٌ **وصحيحة**، والصمتُ
    يأتي بعدها من RLS. فيُقارَن المنويُّ بالواقع، ويُرفع هذا إن اختلفا.
    """


def _require_admin():
    """بعد `require_identity()` لا قبله: الإدارةُ صفةُ هويةٍ مضبوطة."""
    require_identity()
    # **مؤهَّلٌ بـ`public`**: مسارُ بحث دور الخدمة مخططُه وحدَه، فاسمٌ غيرُ
    # مؤهَّلٍ لا يُحلّ — والفشلُ هنا `ProgrammingError` لا `false`، وهو أرحم.
    with connections["default"].cursor() as cur:
        cur.execute("select public.app_is_admin()")
        if cur.fetchone()[0] is not True:
            raise NotAdmin("هذه النقطةُ لدور الإدارة")


def _as_of(payload):
    """`as_of` اختيارية. الغيابُ يعني `now()`، ويُترك للقاعدة لا لساعة التطبيق."""
    value = (payload or {}).get("as_of")
    return str(value) if value else None


# ═════════════════ المهامّ ═════════════════

def reconcile_projections(payload):
    """مصالحةُ الإسقاطات (§ت-3): `public_listing_count` تُعاد من مصدرها.

    **والإسقاطُ يَنحرف بطبيعته** (MELK-0022): العدُّ يسكن `catalog` والحقيقةُ
    تسكن `listings`، وتُكتب بمعاملتين على اتصالين. فمصالحةٌ دوريةٌ **شرطُ صحّةِ
    التقسيم لا تحسينٌ له** — وبدونها يختفي عقارٌ من القائمة بهدوء.
    """
    as_of = _as_of(payload)
    with connections["listings"].cursor() as cur:
        cur.execute(
            "select property_id, count(*) from listings.listing"
            " where status = 'published'"
            + (" and published_at <= %s::timestamptz" if as_of else "")
            + " group by property_id",
            ([as_of] if as_of else []),
        )
        truth = {str(pid): n for pid, n in cur.fetchall()}

    with connections["default"].cursor() as cur:
        cur.execute("select id, public_listing_count from catalog.property")
        current = {str(pid): n for pid, n in cur.fetchall()}

        drifted = {
            pid: truth.get(pid, 0)
            for pid, n in current.items()
            if n != truth.get(pid, 0)
        }
        # **والمُحصى هو ما وقع لا ما نُوي.** عدُّ `drifted` يُبلِّغ عن إصلاحٍ لم
        # يقع إن منعته سياسة — فيُجمَع `rowcount` من القاعدة نفسِها.
        repaired = 0
        for pid, n in drifted.items():
            cur.execute(
                "update catalog.property set public_listing_count = %s where id = %s",
                [n, pid],
            )
            repaired += cur.rowcount

    if repaired != len(drifted):
        raise SilentNoop(
            f"المصالحةُ نوت إصلاحَ {len(drifted)} صفاً وأصابت {repaired}: "
            "سياسةُ property_write تحصر الكتابةَ في صاحب الصف أو إداريٍّ أدخله، "
            "فكتابةُ مهمةٍ دوريةٍ على صفوف غيرها ترجع UPDATE 0 بلا خطأ. "
            "والمخرَجُ دالةُ SECURITY DEFINER في catalog، لا توسيعُ السياسة."
        )

    return {
        "job": "reconcile_projections",
        "as_of": as_of,
        "examined": len(current),
        "repaired": repaired,
    }


JOBS = {"reconcile_projections": reconcile_projections}


# ═════════════════ المستهلكون ═════════════════

# **القائمةُ مفتوحةٌ للزيادة، والمستهلكُ يفشل بصوت** (#92 · MELK-0021 §4).
# إضافةُ قيمةٍ لاحقاً إلى عقدٍ أُغلق **تكسر كل مستهلك**، وتفريغُ الأرشيف من حدثٍ
# مرفوضٍ **لا يُستدرك**. فالقيمةُ المجهولة **لا تُصنَّف ضمناً `owner`** ولا
# تُسقَط بهدوء: تفشل، ويبقى الحدثُ في الأرشيف ليُعاد استهلاكُه بعد التحديث.
KNOWN_SELLER_TYPES = frozenset({"owner", "developer"})


def listing_published(payload):
    """مستهلكُ `listing.published` في هذه الوحدة: يرفع العدَّ المُسقَط.

    **و`seller_type` يسافر في حِمل كل حدثٍ بقيمته وقت الحدث** (MELK-0015 §6ج)،
    فتصنيفٌ خاطئ اليوم **لا يُصلَح غداً**. ولذلك يُشترى العقدُ المرن الآن
    وتُؤجَّل القيمة.
    """
    seller = (payload or {}).get("seller_type")
    if seller not in KNOWN_SELLER_TYPES:
        raise UnknownSellerType(
            f"seller_type غيرُ معروفٍ لهذا المستهلك: {seller!r}. "
            f"المعروفُ اليوم {sorted(KNOWN_SELLER_TYPES)} والقائمةُ مفتوحةٌ للزيادة — "
            "فالحدثُ لم يُستهلك ولم يُصنَّف، ويبقى في الأرشيف."
        )

    property_id = (payload or {}).get("property_id")
    if not property_id:
        raise UnknownSellerType("property_id ناقصٌ في الحِمل")

    with connections["default"].cursor() as cur:
        cur.execute(
            "update catalog.property set public_listing_count = public_listing_count + 1"
            " where id = %s",
            [property_id],
        )
        touched = cur.rowcount
    if touched != 1:
        raise SilentNoop(
            f"الإسقاطُ لم يمسّ صفاً للعقار {property_id}: إمّا لا وجودَ له، "
            "وإمّا منعته سياسةُ property_write — فالمستهلكُ يجري بهوية الإدارة "
            "وهي لا تكتب على صفوف غيرها. والمخرَجُ دالةُ SECURITY DEFINER."
        )
    return {"contract": "listing.published", "projected": touched}


CONSUMERS = {"listing.published": listing_published}


# ═════════════════ السطح ═════════════════

class _AdminPost(APIView):
    """الحدُّ شبكيٌّ كبقية `/internal/`، والهويةُ تُضبط هنا لا في الطبقة الوسيطة.

    والطبقةُ الوسيطة تضبط الهويةَ من `request.identity` الذي تضعه المصادقة
    قبلها — ولا مصادقةَ على السطح الداخلي، **فالمُجدوِل والناقلُ يُمرِّران
    هويةَ الإدارة في الحِمل**. و`require_identity()` يفشل بصوتٍ بدونها.
    """

    permission_classes = [AllowAny]
    registry: dict = {}
    kind = ""

    def post(self, request, name):
        handler = self.registry.get(name)
        if handler is None:
            return Response({"detail": f"لا {self.kind} بهذا الاسم: {name}"}, status=404)

        payload = request.data if isinstance(request.data, dict) else {}
        actor = payload.get("actor_id")
        try:
            with db_identity(user_id=actor):
                _require_admin()
                return Response(handler(payload))
        except IdentityNotSet as e:
            # **بصوتٍ لا بهدوء**: 401 لا 200 بصفرِ صفوف.
            return Response({"detail": str(e)}, status=401)
        except NotAdmin as e:
            return Response({"detail": str(e)}, status=403)
        except UnknownSellerType as e:
            # **422 لا 200 ولا 204**: الحدثُ لم يُستهلك ولم يُسقَط.
            return Response({"detail": str(e), "consumed": False}, status=422)
        except SilentNoop as e:
            # **409 لا 200**: الشغلُ جرى ولم يقع. والصمتُ هنا أسوأُ من الخطأ،
            # فمهمةٌ دوريةٌ تُبلِّغ نجاحاً كاذباً لا يراها أحد حتى يختفي عقار.
            return Response({"detail": str(e), "applied": False}, status=409)


class JobView(_AdminPost):
    registry = JOBS
    kind = "مهمة"


class EventView(_AdminPost):
    registry = CONSUMERS
    kind = "عقد"
