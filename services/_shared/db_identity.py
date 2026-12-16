"""
ضبط هوية الطلب على مستوى قاعدة البيانات.

ADR-0005 قرار 4: سياسات RLS تقرأ current_setting('app.user_id'). تُضبط بـ SET LOCAL
داخل معاملة. هذه الوحدة هي منظومة الأمان كلها في ملف واحد:

- أي مسار لا يمر بها يعمل بلا هوية. و current_setting(..., true) يرجع فراغاً بدل خطأ،
  فالنتيجة صفوف تختفي بهدوء لا استثناء مرئي.
- is_local=True يجعل القيمة تُمحى عند إغلاق المعاملة. هذا شرط لا تحسين: مع تجميع
  الاتصالات في وضع المعاملة يُعاد استخدام الاتصال بين الطلبات، فقيمة جلسة تتسرّب
  من طلب إلى آخر.
- الطلب المجهول يُضبط إلى فراغ صريح، لا يُترك بلا ضبط، لنفس السبب.
"""

from contextlib import ExitStack, contextmanager

from django.db import connection, connections, transaction

APP_USER = "app.user_id"
APP_SERVICE = "app.service"


def _set_local(name: str, value: str, using: str = "default") -> None:
    with connections[using].cursor() as cur:
        cur.execute("select set_config(%s, %s, true)", [name, value])


@contextmanager
def db_identity(user_id=None, service=None, aliases=None):
    """يفتح معاملة ويضبط الهوية داخلها. يُستخدم في الطلبات وفي الأوامر الإدارية.

    **وعلى كل اتصالٍ تملكه الوحدة، لا على الافتراضي وحده.** وحدةُ نشرٍ بمخططين
    لها دوران واتصالان (MELK-0022)، و`SET LOCAL` على أحدهما لا يراه الآخر —
    فسياساتُ RLS على المخطط الثاني تُطابق هويةً فارغة، **فترجع صفوفاً ناقصةً
    بهدوء** لا خطأً مرئياً. وهذه العلّةُ نفسُها التي كُتبت هذه الوحدة لمنعها.

    والمعاملةُ لكل اتصالٍ على حدة: `transaction.atomic()` بلا `using` تلتفّ حول
    الافتراضي وحده، و`SET LOCAL` خارج معاملةٍ يسقط فوراً.

    **و`aliases` تحصر الفتحَ في اتصالاتٍ بعينها.** والافتراضُ كلُّها، وهو ما
    يلزم طلبَ قراءةٍ يمسّ المخططين. أمّا الكتابةُ عبر الحدّ فتحتاج العكس:
    صفٌّ في `catalog` يُشير إليه صفٌّ في `listings` **يجب أن يُودَع أولاً**،
    وإلا لم يره المفتاحُ الأجنبيّ من الاتصال الآخر — ومعاملتان متوازيتان لا
    تريان بعضهما. وليس هذا نقضاً لـMELK-0022: الثابتُ الذرّي الذي قصده —
    الحالةُ ومدةُ العرض وأولُ حدث سعر — **داخل `listings` كلُّه**، وما يعبر
    الحدَّ إسقاطٌ لا معاملة.
    """
    with ExitStack() as stack:
        for alias in (aliases if aliases is not None else connections):
            stack.enter_context(transaction.atomic(using=alias))
            _set_local(APP_USER, str(user_id) if user_id else "", using=alias)
            _set_local(APP_SERVICE, service or "", using=alias)
        yield


def current_db_identity():
    """ما تراه قاعدة البيانات الآن. للاختبارات والتشخيص."""
    with connection.cursor() as cur:
        cur.execute(
            "select nullif(current_setting(%s, true), ''), "
            "       nullif(current_setting(%s, true), '')",
            [APP_USER, APP_SERVICE],
        )
        return cur.fetchone()


class IdentityNotSet(RuntimeError):
    """يُرفع حين يُطلب عمل يحتاج هوية بلا هوية مضبوطة."""


def require_identity():
    """
    يُستدعى في أي مسار لا يمر بالطبقة الوسيطة — أمر إداري، مهمة مجدولة، وظيفة احتجاز —
    فيفشل بصوت بدل أن يعمل على صفوف فارغة.
    """
    user_id, _ = current_db_identity()
    if not user_id:
        raise IdentityNotSet(
            "لا هوية مضبوطة على الاتصال: استخدم db_identity() قبل أي استعلام"
        )
    return user_id


class DbIdentityMiddleware:
    """
    يضبط الهوية على كل طلب. يملك المعاملة بنفسه، فلا يُشغَّل ATOMIC_REQUESTS:
    معاملة Django تلتف حول العرض لا حول الطبقات، فـ SET LOCAL فيها يسقط قبل العرض.

    يقرأ الهوية من request.identity.user_id، وهو ما تضعه طبقة المصادقة قبله.
    """

    def __init__(self, get_response):
        self.get_response = get_response
        from django.conf import settings

        self.service = getattr(settings, "APP_SERVICE_NAME", "") or ""

    def __call__(self, request):
        identity = getattr(request, "identity", None)
        user_id = getattr(identity, "user_id", None)
        with db_identity(user_id=user_id, service=self.service):
            return self.get_response(request)
