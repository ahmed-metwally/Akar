"""مسارات `identity` الداخلية.

The account read surface (#32), and the account row created at first sign-in
from a Keycloak token (MELK-0042, `.scratch/23-identity-keycloak/` ticket 04).
Registration itself is Keycloak's: no form and no one-time code here.
"""
from django.urls import path

from identity.api.provisioning import AccountProvisionView
from identity.api.views import AccountDetailView, AccountStatusView

urlpatterns = [
    # **الإنشاءُ عند أول دخول** — تناديه البوّابةُ بادّعاءاتِ رمزٍ تحقّقت منه.
    path("accounts", AccountProvisionView.as_view(), name="internal-account-provision"),
    path("accounts/<uuid:user_id>", AccountDetailView.as_view(), name="internal-account"),
    path("accounts/<uuid:user_id>/status", AccountStatusView.as_view(),
         name="internal-account-status"),
]
