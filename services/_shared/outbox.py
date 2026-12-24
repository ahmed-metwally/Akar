"""الكتابةُ في Outbox، والتصريفُ منه — #38 · MELK-0043.

**الناقلُ هو Postgres نفسُه** (MELK-0043): لا وسيطَ رسائل. والحدثُ يُكتب في
**نفس معاملة** الفعل الذي ولّده، فإمّا وقع الفعلُ وكُتب الحدثُ وإمّا لم يقع
واحدٌ منهما — وهذا ما يجعل «تعطُّلَ الناقل لا يمسّ النشر» (§8) صحيحاً بالبناء
لا بالوعد.

**وهذا ليس الأرشيف** (§6 · §ت-17). سجلاتُ Outbox تُشطب بعد النشر **وذلك سلوكُها
المشروع**، والأرشيفُ مخزنٌ مستقلٌّ دائم (#42، لم يُبنَ). ومن يقرأ Outbox تاريخاً
يقرأ ما صُمِّم ليُحذف.
"""
from __future__ import annotations

import json
import uuid
from dataclasses import dataclass

from django.db import connections

# **إصدارُ المخطط يُرفَع ولا يُغيَّر العقدُ في مكانه** (§6): حقلٌ يُضاف يرفع
# الرقمَ وتُودَع عيّنةٌ جديدة، ويبقى القديمُ لأن الأرشيف يحمل أحداثاً بإصداره.
SCHEMA_VERSION = 1

CONTRACTS = (
    "EvidenceApproved",
    "ListingLinkedToProperty",
    "PaymentSettled",
    "ListingPublished",
    "PriceRecorded",
    "ListingArchived",
    "HeartbeatIgnored",
)


class UnknownContract(Exception):
    """عقدٌ لا يعرفه هذا الناشر."""


class MissingClassification(Exception):
    """حدثٌ يَلزمه تصنيفُ وقتِ الحدث ولم يحمله."""


# **التصنيفُ يُرسل مع الحدث أو لا يُنشر الحدث** (§6). والعلّةُ مكتوبةٌ في
# المواصفة: المستهلكُ الذي يحسب الوسيط لا يُسمح له أن يسأل خدمةً أخرى — فكلُّ
# نداءِ رجوعٍ موضعٌ يمكن أن يُنسى أو يفشل، فيُحسب الحدثُ بغير تصنيف **وتدخل
# وحداتُ المطوّر في وسيط الملاك**.
NEEDS_SELLER_TYPE = frozenset({
    "ListingLinkedToProperty", "ListingPublished", "PriceRecorded",
})
NEEDS_MARKAZ = frozenset({"ListingLinkedToProperty", "ListingPublished"})


@dataclass(frozen=True)
class Written:
    event_id: str
    contract: str
    schema_version: int


def publish(schema: str, contract: str, payload: dict, *, using: str = "default") -> Written:
    """يكتب الحدثَ في outbox الخدمة. **يُستدعى داخل معاملة الفعل، لا بعدها.**"""
    if contract not in CONTRACTS:
        raise UnknownContract(
            f"عقدٌ غيرُ معروف: {contract!r}. المعروفُ {sorted(CONTRACTS)} — "
            "والعقودُ تُصدَّر ولا تُغيَّر في مكانها."
        )

    missing = []
    if contract in NEEDS_SELLER_TYPE and not payload.get("seller_type_at_event"):
        missing.append("seller_type_at_event")
    if contract in NEEDS_MARKAZ and not payload.get("markaz_at_event"):
        missing.append("markaz_at_event")
    if missing:
        raise MissingClassification(
            f"{contract} بلا {', '.join(missing)} — والتصنيفُ يُرسل مع الحدث أو "
            "لا يُنشر الحدث (§6): مستهلكُ الوسيط لا يسأل خدمةً أخرى، فحدثٌ بلا "
            "تصنيفٍ يُحسب في الوسيط الخطأ."
        )

    event_id = str(payload.get("event_id") or uuid.uuid4())
    body = {**payload, "event_id": event_id, "schema_version": SCHEMA_VERSION}

    with connections[using].cursor() as cur:
        cur.execute(
            f'insert into "{schema}".outbox (event_id, contract, schema_version, payload)'
            " values (%s, %s, %s, %s::jsonb)"
            # **وصولُ نفسِ الحدث مرتين لا يُنتج صفَّين** — ولا يفشل الناشر.
            " on conflict (event_id) do nothing",
            [event_id, contract, SCHEMA_VERSION, json.dumps(body, ensure_ascii=False)],
        )
    return Written(event_id, contract, SCHEMA_VERSION)


def pending(schema: str, limit: int = 100, *, using: str = "default") -> list[dict]:
    """دفعةٌ من المعلَّق، بترتيب الوقوع."""
    with connections[using].cursor() as cur:
        cur.execute(
            f'select event_id, contract, schema_version, payload, attempts'
            f'  from "{schema}".outbox'
            "  where delivered_at is null"
            "  order by occurred_at, event_id"
            "  limit %s",
            [limit],
        )
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def mark_delivered(schema: str, event_id: str, *, using: str = "default") -> None:
    with connections[using].cursor() as cur:
        cur.execute(
            f'update "{schema}".outbox'
            "    set delivered_at = now(), attempts = attempts + 1, last_error = null"
            "  where event_id = %s and delivered_at is null",
            [event_id],
        )


def mark_failed(schema: str, event_id: str, error: str, *, using: str = "default") -> None:
    """**الفشلُ يُكتب ولا يُبتلع** (§ت-5): فشلُ دفعةٍ لا يمنع البقية، والمتبقي
    يُلتقط في الدورة التالية — وبغير `last_error` يُقرأ الفشلُ تأخُّراً."""
    with connections[using].cursor() as cur:
        cur.execute(
            f'update "{schema}".outbox'
            "    set attempts = attempts + 1, last_error = %s"
            "  where event_id = %s and delivered_at is null",
            [error[:2000], event_id],
        )


def already_consumed(schema: str, event_id: str, *, using: str = "default") -> bool:
    with connections[using].cursor() as cur:
        cur.execute(
            f'select 1 from "{schema}".consumed_event where event_id = %s', [event_id]
        )
        return cur.fetchone() is not None


def record_consumed(schema: str, event_id: str, contract: str, *, using: str = "default") -> bool:
    """يُسجّل الاستهلاك. يرجع False إن كان مُستهلَكاً من قبل.

    **المفتاحُ `event_id` لا وقتُ الوصول** (§244): الناقلُ يعيد التسليم، ووقتُ
    الوصول يختلف بين تسليمين لنفس الحدث — فمفتاحٌ عليه لا يُبطل شيئاً.
    """
    with connections[using].cursor() as cur:
        cur.execute(
            f'insert into "{schema}".consumed_event (event_id, contract)'
            " values (%s, %s) on conflict (event_id) do nothing",
            [event_id, contract],
        )
        return cur.rowcount == 1
