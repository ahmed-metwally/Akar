"""مسارات `identity` الداخلية.

Registration, one-time code and account creation (#65), and the account read
surface (#32): the four name parts and the account type are stored, so
something must be able to read them back.
"""
from django.urls import path

from identity.api.registration import RegistrationStartView, RegistrationVerifyView
from identity.api.views import AccountDetailView, AccountStatusView

urlpatterns = [
    # **مسارُ التسجيل** (#65): رقم ← رمزٌ لمرة واحدة ← حساب. وهو ما تنتظره
    # شاشاتُ `10/01` — فالجداولُ وحدَها لا تُسجِّل أحداً.
    path("registration/start", RegistrationStartView.as_view(), name="registration-start"),
    path("registration/verify", RegistrationVerifyView.as_view(), name="registration-verify"),
    path("accounts/<uuid:user_id>", AccountDetailView.as_view(), name="internal-account"),
    # **ما تناديه طبقةُ المصادقة على كل طلب** (`gateway/api/authentication.py`):
    # بغيره تُجيب `identity` بـ404، فتُترجمها البوّابةُ 503 — **ولا يمرّ أحد**.
    path("accounts/<uuid:user_id>/status", AccountStatusView.as_view(),
         name="internal-account-status"),
]
