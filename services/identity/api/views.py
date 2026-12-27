"""حدُّ القراءة الداخليُّ للحساب — #32.

**داخليٌّ لا مواجِه**: الـGateway هو السطحُ الوحيد الذي يراه عميل (MELK-0014)،
وهذه الوحدةُ تُقرأ منه. ومسارُ التسجيل نفسُه — الرمزُ لمرةٍ وحدُّ المعدّل
وإنشاءُ الحساب — يهبط في #65، وهذا يرجع ما يُخزَّن لا ما يُنشَأ.

**ولا شيءَ في هذا الرد يحمل درجةَ اكتمالٍ للاسم** (MELK-0016 §4): اكتمالُ
الاسم شرطُ قبولٍ في القاعدة لا مقياسُ جودةٍ يُعرض، ودرجةٌ عليه تصير ترتيباً.
"""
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
