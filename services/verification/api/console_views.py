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
from django.db import connection
from django.http import Http404, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.http import require_http_methods

from _shared import dev_document_store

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
        )

    return render(
        request,
        "console/evidence.html",
        {
            "e": view,
            "docs": docs,
            "notes": notes,
            "reviewer": reviewer,
            "error": error,
            "projected": projected,
            "projected_detail": detail,
        },
    )


def _documents(lister_id):
    """وصفُ أوراق المُعلِن. **ولا محتوى فيها ولا مسارُ تخزين** (هجرة `0008`)."""
    if not lister_id:
        return []
    with connection.cursor() as cur:
        cur.execute(
            "select document_id, kind, byte_size, uploaded_at, key_ref"
            " from verification.documents_for_lister(%s)",
            [str(lister_id)],
        )
        rows = cur.fetchall()
    return [
        {
            "document_id": str(r[0]),
            "kind": r[1],
            "kind_label": review.DOC_LABEL.get(r[1], r[1]),
            "byte_size": r[2],
            "uploaded_at": r[3].isoformat() if r[3] else None,
            # ويُقرأ فيُعرف أن الورقةَ من بيئة تطوير لا من مخزنٍ حقيقي.
            "is_dev": (r[4] or "").startswith("dev:"),
        }
        for r in rows
    ]


@require_http_methods(["GET"])
def document(request, document_id):
    """ورقةٌ واحدة — **بإذنٍ أُنشئ في معاملةٍ سابقة واستُهلك هنا**.

    خطوتان لا واحدة (MELK-0002): `authorize_document_read` تفحص الصلاحيةَ وتكتب
    في سجلِّ الوصول وتُصدر إذناً، ثم `read_verification_document` تُسلِّم الصفَّ
    بذلك الإذن. **والترتيبُ هو الحدّ**: من سلّم ثم سجّل، سلّم ولم يُسجَّل.

    **وتُقدَّم `Content-Disposition: inline` بسياسةِ محتوىً مغلقةٍ ولا تُدرَج في
    الصفحة**: الورقةُ ملفٌّ رفعه مستخدم، وSVG يحمل سكربتاً. وعرضُها داخل مستند
    اللوحة يُشغِّل ذلك السكربتَ على نطاق اللوحة — **بجلسة المراجِع ومستنداتِ
    الناس**. فالقالبُ يعرضها في `<img>` من هذا المسار، و`default-src 'none'`
    تُبطل ما قد تطلبه من الشبكة.
    """
    reviewer, redirect = _guard(request)
    if redirect:
        return redirect

    with db_identity(reviewer.app_user_id, "verification"):
        with connection.cursor() as cur:
            cur.execute(
                "select verification.authorize_document_read(%s)", [str(document_id)]
            )
            grant = cur.fetchone()[0]
    with db_identity(reviewer.app_user_id, "verification"):
        with connection.cursor() as cur:
            cur.execute(
                "select storage_path, key_ref from"
                " verification.read_verification_document(%s, %s)",
                [str(document_id), str(grant)],
            )
            row = cur.fetchone()
    if row is None:
        raise Http404

    storage_path, key_ref = row[0], row[1]
    if not str(key_ref or "").startswith("dev:"):
        # مخزنٌ حقيقيٌّ لم يُبنَ بعد (قرار `08/06`). ولا يُخمَّن مكانُه.
        return HttpResponse(
            "هذه الورقةُ في مخزنٍ غيرِ مخزن التطوير، ولا قارئَ له بعد.",
            status=501,
            content_type="text/plain; charset=utf-8",
        )

    data = dev_document_store.get(storage_path)
    response = HttpResponse(data, content_type="image/svg+xml")
    response["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'"
    response["X-Content-Type-Options"] = "nosniff"
    response["Content-Disposition"] = "inline"
    response["Referrer-Policy"] = "no-referrer"
    return response
