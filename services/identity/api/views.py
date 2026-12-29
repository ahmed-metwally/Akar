"""حدُّ القراءة الداخليُّ للحساب — #32.

**داخليٌّ لا مواجِه**: الـGateway هو السطحُ الوحيد الذي يراه عميل (MELK-0014)،
وهذه الوحدةُ تُقرأ منه. ومسارُ التسجيل نفسُه — الرمزُ لمرةٍ وحدُّ المعدّل
وإنشاءُ الحساب — يهبط في #65، وهذا يرجع ما يُخزَّن لا ما يُنشَأ.

**ولا شيءَ في هذا الرد يحمل درجةَ اكتمالٍ للاسم** (MELK-0016 §4): اكتمالُ
الاسم شرطُ قبولٍ في القاعدة لا مقياسُ جودةٍ يُعرض، ودرجةٌ عليه تصير ترتيباً.
"""
from _shared.db_identity import db_identity
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from identity.api.models import AppUser


class AccountDetailView(APIView):
    """`GET /api/v1/accounts/<uuid>` — الأجزاءُ الأربعةُ ونوعُ الحساب.

    والمسارُ تحت `api/v1/` كبقية مسارات هذه الوحدة، وهي لا يراها عميل: الـGateway
    وحدَه يصل إليها (MELK-0014).
    """

    permission_classes = [AllowAny]

    def get(self, request, user_id):
        try:
            user = AppUser.objects.get(pk=user_id)
        except AppUser.DoesNotExist:
            return Response({"detail": "لا حساب بهذا المعرّف"}, status=404)

        return Response(
            {
                "account_id": str(user.id),
                # **مفصولاً كما يُخزَّن**: تركيبُه هنا ثم تقطيعُه عند المستهلك
                # يُعيد الخسارةَ التي فُصل الاسمُ لتجنّبها.
                "name": {
                    "given": user.given_name,
                    "father": user.father_name,
                    "grandfather": user.grandfather_name,
                    "family": user.family_name,
                },
                # ومركَّباً للعرض وحدَه، مُشتقّاً من القاعدة لا مُركَّباً هنا.
                "display_name": user.display_name,
                "account_type": user.account_type,
            }
        )


class AccountStatusView(APIView):
    """`GET /internal/accounts/<uuid>/status` — أمحظورٌ هذا الحساب؟

    **ما تسأله البوّابةُ عند كل طلبٍ مُصادَق** (`gateway/clients/identity.py`)،
    وتردّ 503 على كلِّ ما ليس `false` صريحة. **فبغير هذا المنظر لا ينجح طلبٌ
    مُصادَقٌ واحد** — وهو ما كان واقعاً قبل هذا الإصلاح.

    **ولا يرجع إلا الحظر**: الاسمُ ونوعُ الحساب في المسار أعلاه، ومن يسأل عن
    الحظر لا يلزمه غيرُه — **وردٌّ أوسعُ من السؤال سطحٌ أوسعُ من الحاجة**.
    """

    permission_classes = [AllowAny]

    def get(self, request, user_id):
        # **بهوية الحساب نفسه**: RLS يحجب الصفَّ عن نداءٍ بلا هوية، والبوّابةُ
        # لا تسأل إلا عن حسابٍ تحقّقت من توقيع رمزه قبل السؤال.
        with db_identity(user_id=str(user_id), service="identity"):
            try:
                user = AppUser.objects.only("is_blocked").get(pk=user_id)
            except AppUser.DoesNotExist:
                return Response({"detail": "لا حساب بهذا المعرّف"}, status=404)
        return Response({"is_blocked": bool(user.is_blocked)})
