"""الحسابُ يُنشأ عند أول دخول — تذكرة 04 من `.scratch/23-identity-keycloak/`.

**MELK-0042**: Keycloak يُسجِّل ويُدخِل، و`app_user.id = sub`. فصفُّ `app_user`
لا يُنشئه نموذجُ تسجيلٍ هنا، بل البوّابةُ حين ترى رمزاً صحيحاً لحسابٍ لا صفَّ له.
وبغير الصفّ يسقط كلُّ مفتاحٍ أجنبيٍّ يشير إلى `identity.app_user(id)` عند أول فعل.

**مرةً واحدة، ولا يُحدَّث من بعد**: `on conflict (id) do nothing`. فما في القاعدة
هو الحَكَم، لا ما في الرمز: نوعُ الحساب خاصةً — مطوّرٌ يغيّر نوعَه في صفحة Keycloak
فيصير فرداً لا يُفلت بذلك من بوابة المشروع (MELK-0012).

**و`sub` لا يُكتب في غير `id`** (MELK-0042، خطةُ ترحيل المعرّفات): لا عمودَ يحمل
`realm` ولا `iss`، فاستبدالُ المزوّد يمسّ طبقةَ الدخول وحدَها.
"""
from __future__ import annotations

import uuid

from django.db import connections
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from _shared.db_identity import db_identity
from identity.api.models import AccountType

NAME_FIELDS = (
    ("given_name", "الاسم"),
    ("father_name", "اسم الأب"),
    ("grandfather_name", "اسم الجد"),
    ("family_name", "اسم العائلة"),
)


class AccountProvisionView(APIView):
    """`POST /internal/accounts` — صفُّ الحساب بمعرّف Keycloak، إن لم يوجد.

    201 حين يُنشأ، و200 حين كان قائماً. **والجسمُ من البوّابة لا من المتصفح**: هي
    التي تحقّقت من توقيع الرمز، وتنقل ادّعاءاتِه كما هي.
    """

    permission_classes = [AllowAny]

    def post(self, request):
        d = request.data
        try:
            account_id = str(uuid.UUID(str(d.get("account_id") or "")))
        except ValueError:
            return Response({"detail": "account_id ليس UUID"}, status=400)

        parts = [str(d.get(k) or "").strip() for k, _ in NAME_FIELDS]
        missing = [label for (_, label), v in zip(NAME_FIELDS, parts) if not v]
        if missing:
            # **ولا يُخترع جزءٌ ناقص** (`identity/0003`): الرمزُ بلا اسمٍ رباعيٍّ يعني
            # نطاقاً ضُبط خطأً، وحسابٌ بأجزاءٍ مخترَعةٍ يسري في مطابقة الأسماء.
            return Response({"detail": f"ناقص في الرمز: {'، '.join(missing)}"}, status=400)

        account_type = str(d.get("account_type") or "").strip()
        if account_type not in AccountType.values:
            return Response(
                {"detail": "نوعُ الحساب: فرد أو مطوّر", "allowed": list(AccountType.values)},
                status=400,
            )

        phone = str(d.get("phone") or "").strip()
        if not phone:
            return Response({"detail": "ناقص في الرمز: رقم الموبايل"}, status=400)
        email = str(d.get("email") or "").strip() or None

        with db_identity(user_id=None, service="auth"):
            with connections["default"].cursor() as cur:
                cur.execute(
                    "insert into identity.app_user"
                    " (id, phone, email, given_name, father_name, grandfather_name,"
                    "  family_name, account_type)"
                    " values (%s, %s, %s, %s, %s, %s, %s, %s::identity.account_type)"
                    " on conflict (id) do nothing returning id",
                    [account_id, phone, email, *parts, account_type],
                )
                created = cur.fetchone() is not None

        return Response({"account_id": account_id, "created": created},
                        status=201 if created else 200)
