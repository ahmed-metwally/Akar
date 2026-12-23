"""إدخالُ إعلانِ مالكٍ حقيقيٍّ بيد، قبل أن تكتمل شاشاتُ المُعلِن (تذكرة 02).

**وأمرٌ إداريّ لا نقطةُ HTTP**: التذكرةُ تشترط ألّا يكون للمسار الإداري أثرٌ على
الـ Gateway العام (MELK-0025)، وأمرُ إدارةٍ يُنفَّذ على الخادم **لا سطحَ له
أصلاً** — فالشرطُ مُستوفىً بالبناء لا بالترتيب.

**ولا يَنشر.** الإعلانُ يخرج من هنا `draft` ينتظر المراجعةَ كما ينتظرها إعلانُ
مالكٍ ملأ نموذجه بنفسه: الفرقُ في مَن يملأ النموذج لا في ما يُشترط
(MELK-0004). والقاعدةُ تحرس ذلك بقيدٍ لا بنيّة — `listing_published_needs_proof`.

**وليست إعلاناتٍ مُلفَّقة**: العقارُ حقيقيٌّ ومالكُه وافق، ويجب أن يكون حسابُه
مسجَّلاً فعلاً.

**والأمرُ يأخذ معرّفَي حسابٍ لا رقمَي هاتف.** والرقمُ أيسرُ على اليد، لكنّ
تحويلَه إلى حسابٍ قراءةٌ من `identity.app_user` — وهو جدولُ `identity` خلف حدٍّ
لا يعبره هذا الدور، ولا يجوز أن يعبره. والبحثُ عنه هنا كان يفشل بـ«permission
denied» عند أول نداء.

**ووجودُ الحسابين مُتحقَّقٌ منه رغم ذلك**: المفتاحُ الأجنبيُّ على `app_user`
يُنفَّذ بصلاحية مالك الجدول لا بصلاحية المنادي، **فمعرّفٌ لا حسابَ له يُرفض
الإدراجُ به** — تحقُّقٌ بلا قراءة.

مثال:

    python catalog_listings/manage.py enter_listing \\
        --admin-id <uuid> --owner-id <uuid> \\
        --area-id EG1305 --type apartment --area 160 \\
        --purpose sale --price 1450000 --rooms 3 --bathrooms 2 \\
        --finishing "سوبر لوكس" --floor 4 --lat 30.587 --lon 31.502
"""
import json
import re
import uuid as uuidlib
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import IntegrityError, connections
from django.utils import timezone

from _shared.db_identity import db_identity
from catalog_listings.api import areas
from catalog_listings.api.read import PROPERTY_TYPES
from catalog_listings.api.write_models import ListingDraft, ListingEvent

ADMIN_ENTERED = "admin_entered"


def _uuid(value: str, label: str) -> str:
    try:
        return str(uuidlib.UUID(str(value)))
    except (ValueError, AttributeError, TypeError) as exc:
        raise CommandError(f"{label} ليس معرّفاً صالحاً: {value!r}") from exc


def resolve_area(area_id):
    """يُرجع (اسمَ المركز المهجور، أسلافَ العقدة) لعقدةٍ في شجرة مصر.

    **ومُستخرَجٌ ليُشارَك**: أمرُ الدفعة (`seed_listings`) يكتب عبر `_write`
    نفسِه، واشتقاقُ اسم المركز من العقدة ثابتٌ من ثوابت المنتج (MELK-0031)
    — فنسخةٌ ثانيةٌ منه تنحرف بصمتٍ عن الأولى.
    """
    area = areas.node(area_id)
    if area is None:
        raise CommandError(f"لا عقدةَ بهذا المعرّف في شجرة المناطق: {area_id}.")
    # النصُّ المهجور يُشتقّ من العقدة: المركزُ هو العقدةُ نفسُها إن كانت
    # مركزاً، وإلا فسَلَفُها من المستوى الثاني.
    markaz_node = area if area["level"] == 2 else next(
        (a for a in area["ancestors"] if a["level"] == 2), area
    )
    markaz = re.sub(r"^(مركز|قسم)\s+", "", markaz_node["name_ar"]).strip()
    return markaz, area["ancestors"]


class Command(BaseCommand):
    help = "يُدخل عقاراً وإعلاناً لمالكٍ حقيقي، مسوماً بمَن أدخله. ولا يَنشر."

    def add_arguments(self, parser):
        parser.add_argument("--admin-id", required=True,
                            help="معرّفُ حساب المُدخِل — يُسجَّل أثراً على الصفّين.")
        parser.add_argument("--owner-id", required=True,
                            help="معرّفُ حساب المالك الحقيقي، ويجب أن يكون مسجَّلاً.")
        # **العقدةُ لا النصّ** (MELK-0031): `catalog.property.area_id` صار
        # إلزامياً، وصفحةُ القرية تُبنى عليه. و`--markaz` بقي مُشتقّاً من
        # العقدة لا مُدخَلاً، فلا يكتب أحدٌ اسماً لا يوافق الشجرة.
        parser.add_argument("--area-id", required=True,
                            help="معرّفُ العقدة في شجرة مصر الإدارية، مثل EG1305 "
                                 "(مركز أبوكبير) أو عقدةُ قريةٍ تحته.")
        parser.add_argument("--type", required=True,
                            help="من معجم القاعدة: " + " · ".join(sorted(PROPERTY_TYPES)))
        parser.add_argument("--area", required=True, type=Decimal)
        parser.add_argument("--area-unit", default="sqm", choices=["sqm", "feddan"])
        parser.add_argument("--lat", required=True, type=float)
        parser.add_argument("--lon", required=True, type=float)
        parser.add_argument("--purpose", required=True, choices=["sale", "rent"])
        parser.add_argument("--price", required=True, type=Decimal)
        parser.add_argument("--rooms", type=int)
        parser.add_argument("--bathrooms", type=int)
        parser.add_argument("--finishing")
        parser.add_argument("--floor", type=int)
        parser.add_argument("--note", default="",
                            help="سطرٌ يُحفظ في السجل: من أين جاء هذا الإعلان.")

    def handle(self, *args, **options):
        if options["type"] not in PROPERTY_TYPES:
            raise CommandError(
                f"نوعٌ خارج معجم القاعدة: {options['type']}. "
                "والمعجمُ: " + " · ".join(sorted(PROPERTY_TYPES))
            )
        if options["price"] <= 0 or options["area"] <= 0:
            raise CommandError("السعرُ والمساحةُ أكبرُ من صفر.")

        admin_id = _uuid(options["admin_id"], "معرّفُ المُدخِل")
        owner_id = _uuid(options["owner_id"], "معرّفُ المالك")
        if admin_id == owner_id:
            raise CommandError(
                "المُدخِلُ والمالكُ حسابٌ واحد. والإدخالُ الإداري أثرٌ يُميّز، "
                "فمالكٌ يُدخل لنفسه يَستعمل مساره لا هذا."
            )

        options["markaz"], options["_ancestors"] = resolve_area(options["area_id"])
        now = timezone.now()
        try:
            property_id, listing = self._write(admin_id, owner_id, now, options)
        except IntegrityError as exc:
            # ومنها معرّفٌ لا حسابَ له: المفتاحُ الأجنبيُّ يمسكه، ونصُّ Postgres
            # وحدَه يُقرأ لغزاً لمن يُدخل إعلاناً.
            raise CommandError(
                "رُفض الإدراج. وأشيعُ سببٍ معرّفُ حسابٍ لا وجودَ له "
                f"(المُدخِل {admin_id} أو المالك {owner_id}).\n{exc}"
            ) from exc
        self.stdout.write(
            f"أُدخل بالأثر: العقار {property_id} · الإعلان {listing.id}\n"
            # الرقمُ المعلن يُطبع هنا لأنه ما يُقال للمالك في التليفون — والمعرّفُ
            # أعلاه للنظام. وتملؤه القاعدةُ، فيُستردّ في `returning` عند الحفظ.
            f"رقمُ الإعلان المعلن: {listing.reference} · الحالة draft.\n"
            "ولا يُنشر قبل أن يُقبل دليلُ الملكية في مساره."
        )

    def _write(self, admin_id, owner_id, now, options):
        attributes = {
            key: options[key]
            for key in ("rooms", "bathrooms", "finishing", "floor")
            if options[key] is not None
        }

        # **معاملتان لا واحدة، والترتيبُ شرط.** العقارُ في `catalog` والإعلانُ
        # في `listings`، على اتصالين بدورين — ومعاملتان متوازيتان لا ترى
        # إحداهما صفوفَ الأخرى، فمفتاحُ `listing.property_id` لا يجد عقاراً لم
        # يُودَع بعد.
        #
        # وليس هذا نقضاً لـMELK-0022: الثابتُ الذرّي الذي قصده — الحالةُ ومدةُ
        # العرض وأولُ حدث سعر — **داخل `listings` كلُّه**، وهو محفوظٌ في
        # المعاملة الثانية. وما يعبر الحدَّ إسقاطٌ لا معاملة.
        #
        # وعقارٌ بلا إعلانٍ حالةٌ مشروعة لا يُتيَّمٌ مهجور: المُعلِن يُنشئ
        # العقار قبل أن يُقدّم إثباته، فقد يوجد عقارٌ لم يُقبل عنه إثباتٌ قطّ
        # (MELK-0017).
        with db_identity(user_id=admin_id, service="catalog_listings",
                         aliases=["default"]):
            # **الموضعُ الوحيد في المشروع الذي تُكتب فيه الإحداثيةُ الدقيقة.**
            # وبـ SQL مؤهَّلٍ لا بالـ ORM: دوالُّ PostGIS في `public`، و
            # `search_path` مضبوطٌ على `pg_catalog` وحده كي لا يُحلّ اسمٌ غيرُ
            # مؤهَّل إلى جدول خدمةٍ أخرى بالصدفة (`_shared/settings_base.py`).
            # فإرخاؤه ليَحلَّ اسمُ الدالّة يُعيد فتح ما أُغلق لسببٍ آخر، والتأهيلُ
            # هنا يحلّ المسألة في موضعها. والمُشغِّلُ في القاعدة يحسب
            # `approx_center` المُزاح عند هذا الإدراج.
            with connections["default"].cursor() as cur:
                cur.execute(
                    "insert into catalog.property (owner_id, type, markaz, area_id,"
                    " area_size, area_unit, location, approx_radius_m, attributes,"
                    " public_listing_count, entered_by, entered_at, created_at)"
                    " values (%s, %s, %s, %s, %s, %s,"
                    "   public.st_point(%s, %s)::public.geography,"
                    "   %s, %s::jsonb, 0, %s, %s, %s) returning id",
                    [owner_id, options["type"], options["markaz"],
                     options["area_id"], options["area"],
                     options["area_unit"], options["lon"], options["lat"],
                     settings.PROPERTY_APPROX_RADIUS_M,
                     json.dumps(attributes, ensure_ascii=False),
                     admin_id, now, now],
                )
                property_id = cur.fetchone()[0]

        # والإعلانُ وحدثُه في معاملةٍ واحدة على `listings`، بعد أن أُودع العقار.
        with db_identity(user_id=admin_id, service="catalog_listings",
                         aliases=["listings"]):
            listing = ListingDraft.objects.create(
                property_id=property_id,
                owner_id=owner_id,
                purpose=options["purpose"],
                price=options["price"],
                # **لا نشرَ من هنا**، والقاعدةُ ترفضه بقيدٍ على كل حال.
                status="draft",
                seller_type="owner",
                # **الإسقاطُ يُكتب مع الإعلان لا بعده** (MELK-0022): هذه نسخُ
                # قراءةٍ للصفات التي يُرشَّح بها، فيقع الترشيحُ كلُّه داخل
                # `listings` بدل قائمةِ معرّفاتٍ تُبنى في كل طلب. والمصدرُ
                # يبقى العقار، وهذه الكتابةُ هي نفسُها القيمُ التي أُدخلت به.
                markaz=options["markaz"],
                area_id=options["area_id"],
                # **بنفس ترتيب محفِّز العقار**: العقدةُ ثم أقربُ الأسلاف
                # فأبعدُها. و`@>` لا يبالي بالترتيب، لكنّ نسختين بترتيبين
                # تُغري من يقرأ `area_path[1]` ظانّاً أنه الأب — فيصيب في
                # العقار ويُخطئ في الإعلان بلا خطأٍ ظاهر.
                area_path=[options["area_id"]] + [
                    a["id"] for a in sorted(options["_ancestors"],
                                            key=lambda a: a["level"], reverse=True)
                ],
                property_type=options["type"],
                rooms=options["rooms"],
                bathrooms=options["bathrooms"],
                finishing=options["finishing"],
                floor=options["floor"],
                area_size=options["area"],
                area_unit=options["area_unit"],
                ownership_proven=False,
                entered_by=admin_id,
                entered_at=now,
                created_at=now,
            )
            ListingEvent.objects.create(
                listing_id=listing.id,
                type=ADMIN_ENTERED,
                actor_id=admin_id,
                payload={
                    "property_id": str(property_id),
                    "owner_id": owner_id,
                    "note": options["note"],
                },
                occurred_at=now,
            )
        return property_id, listing
