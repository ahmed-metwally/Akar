"""The Gateway's one way of talking to `identity`.

One module per inter-service dependency (issue #71): every call to identity
goes through here, so the timeout, the error and the malformed answer are
handled in one place and tested in one place.

The issue cites this seam as "ADR-0005 قرار 7", but that ADR's own notice keeps
only decisions 1, 3, 4 and 5, and AGENTS.md says nothing is built on the
superseded series — so the rule stands on the issue, not on that citation.
"""
from urllib.parse import quote

from django.conf import settings

from _shared.service_client import ServiceClient

SERVICE = "identity"


def _client() -> ServiceClient:
    return ServiceClient(
        service=SERVICE,
        base_url=settings.IDENTITY_BASE_URL,
        timeout=settings.IDENTITY_TIMEOUT_SECONDS,
    )


def account_status(account_id: str) -> dict:
    """Whether this account may still be let in.

    The contract identity serves (issue #65):
        GET /internal/accounts/<id>/status -> {"is_blocked": bool}
    """
    return _client().get_json(f"/internal/accounts/{quote(account_id, safe='')}/status")


def account_detail(account_id: str) -> dict:
    """The account's four name parts and its type, as identity stores them.

        GET /internal/accounts/<id> ->
            {"account_id", "name": {given, father, grandfather, family},
             "display_name", "account_type"}
    """
    return _client().get_json(f"/internal/accounts/{quote(account_id, safe='')}")


def registration_start(payload: dict) -> dict:
    """يبدأ التسجيل: رقمٌ وبصمةُ جهازٍ ⟵ تحدٍّ ومدّةُ صلاحيته.

        POST /internal/registration/start -> {"challenge_id", "expires_in"}

    **وتُمرَّر حالاتُ الحدّ والتعطُّل كما هي** (تذكرة #252): الجارةُ تُفرِّق حدَّ
    الرقم عن حدِّ الجهاز بـ`scope`، وتعطُّلَ المزوّد بـ`reason`. وإعادةُ صياغتها
    هنا تجعل الرسالةَ أعمَّ من رسالة من يعرف.
    """
    return _client().post_json("/internal/registration/start", payload)


def registration_verify(payload: dict) -> dict:
    """يُتمّ التسجيل: تحدٍّ ورمزٌ والاسمُ الرباعيُّ والنوع ⟵ حسابٌ ورمزُ وصول.

        POST /internal/registration/verify -> {"account_id", "access_token", "created"}
    """
    return _client().post_json("/internal/registration/verify", payload)
