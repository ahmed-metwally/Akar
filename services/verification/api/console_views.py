"""لوحةُ المراجعة — الصفحاتُ التي يراها المراجِع.

**وهي على هذه الخدمة لا على تطبيق الويب** (MELK-0025 · تذكرة 11/04): المستنداتُ
ومفاتيحُها مملوكةٌ لـ`verification`، وخدمةُ واجهةٍ ثانية تحتاج أن تصل إليها —
أي تُنشئ **منفذاً ثانياً إلى المخزن السرّي**. فالفصلُ بالنطاق والمصادقة
والشبكة، لا بعدد العمليات.

**ولا مسارَ لهذه الصفحات على الـ Gateway العام.** الـ Gateway لا يعرفها، وفحصٌ
في `services/tests` يُثبت ذلك ويمنع عودتَها سهواً.
"""
from __future__ import annotations

from django.conf import settings
from django.http import Http404, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from . import decisions, review, reviewer_auth as auth
from _shared.db_identity import db_identity


def _guard(request):
    """من لا جلسةَ له يُرسَل إلى الدخول، ومعه وجهتُه كي يعود إليها."""
    reviewer = auth.current(request)
    if reviewer is None:
        return None, HttpResponseRedirect(
            f"{reverse('console-login')}?next={request.get_full_path()}"
        )
    return reviewer, None


@require_http_methods(["GET", "POST"])
def login(request):
    if auth.current(request) is not None:
        return HttpResponseRedirect(reverse("console-queue"))

    error = None
    if request.method == "POST":
        reviewer = auth.authenticate(
            request.POST.get("username", ""),
            request.POST.get("password", ""),
            request.POST.get("code", ""),
        )
        if reviewer is None:
            # **رسالةٌ واحدةٌ لكلِّ فشل** — انظر `reviewer_auth.authenticate`.
            error = "بياناتُ دخولٍ غير صحيحة."
        else:
            auth.touch(reviewer)
            nxt = request.POST.get("next") or reverse("console-queue")
            # **لا نقفز إلا داخل اللوحة**: `next` قادمٌ من الطلب، ووجهةٌ
            # خارجيةٌ فيه تحوّل صفحةَ الدخول إلى منصّةِ تصيُّد.
            if not nxt.startswith("/console/"):
                nxt = reverse("console-queue")
            response = HttpResponseRedirect(nxt)
            auth.start(response, reviewer)
            return response

    return render(
        request,
        "console/login.html",
        {"error": error, "next": request.GET.get("next", "")},
    )


@require_http_methods(["POST"])
def logout(request):
    response = HttpResponseRedirect(reverse("console-login"))
    auth.end(response)
    return response


@require_http_methods(["GET"])
def queue(request):
    reviewer, redirect = _guard(request)
    if redirect:
        return redirect
    with db_identity(reviewer.app_user_id, "verification"):
        data = review.queue(
            page=request.GET.get("page", 1),
            size=getattr(settings, "REVIEW_QUEUE_PAGE_SIZE", 25),
        )
    return render(request, "console/queue.html", {"q": data, "reviewer": reviewer})


@require_http_methods(["GET", "POST"])
def evidence(request, evidence_id):
    reviewer, redirect = _guard(request)
    if redirect:
        return redirect

    error = None
    projected = None
    detail = None
    if request.method == "POST":
        try:
            _row, projected, _published, detail = decisions.apply(
                evidence_id,
                request.POST.get("decision"),
                request.POST.get("rule_note"),
                request.POST.get("rejection_note"),
                reviewer.app_user_id,
            )
        except Exception as exc:  # noqa: BLE001
            # دالّةُ القاعدة تسمّي الشرطَ الذي سقط، ونصُّها هو الرسالة:
            # «قرارٌ غير مقبول» لا يقول للمراجِع ما يُصلحه.
            error = str(exc)

    with db_identity(reviewer.app_user_id, "verification"):
        view = review.detail(evidence_id)
        if view is None:
            raise Http404
        notes = review.rule_notes(
            doc_kind=view.get("primary_doc_kind"),
            relation=view.get("meter_relation"),
        )

    return render(
        request,
        "console/evidence.html",
        {
            "e": view,
            "notes": notes,
            "reviewer": reviewer,
            "error": error,
            "projected": projected,
            "projected_detail": detail,
        },
    )
