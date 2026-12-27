"""مسارات `identity` الداخلية.

Registration, one-time code and account creation land here (#65). The account
read surface exists now (#32): the four name parts and the account type are
stored, so something must be able to read them back.
"""
from django.urls import path

from identity.api.views import AccountDetailView

urlpatterns = [
    path("accounts/<uuid:user_id>", AccountDetailView.as_view(), name="internal-account"),
]
