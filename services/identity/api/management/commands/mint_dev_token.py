"""رمزُ وصولٍ للتطوير — **ولا مسارَ تسجيلِ دخولٍ بعد**.

`services/identity/api/urls.py` فارغٌ بنصِّه، و`issue_access_token` **لا يناديها
إلا `test_gateway.py`**. فلا يستطيع مالكٌ حقيقيٌّ أن يحصل على رمز، ومسارُ الرفع
المُصادَق (#244) لا يُجرَّب من المتصفح.

**وهذا الأمرُ يسدّ ذلك للتطوير وحدَه**: يُصدِر رمزاً لحسابٍ قائمٍ فتُجرَّب
النقطةُ بـcurl. **وليس تسجيلَ دخول** — لا كلمةَ سرٍّ ولا تحقُّقَ من أحد، فمن
ملك الصَّدَفة أصدر رمزاً لأيِّ حساب. ولذلك يرفض العملُ خارج `DEBUG`.

    python manage.py mint_dev_token --account <uuid>
    python manage.py mint_dev_token --any-lister

ويُستبدل كلُّه بـKeycloak (MELK-0042 · #195–#200).
"""
import sys
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from _shared.session_token import issue_access_token  # noqa: E402


class Command(BaseCommand):
    help = "يُصدِر رمزَ وصولٍ لحسابٍ قائم — للتطوير وحدَه."

    def add_arguments(self, parser):
        parser.add_argument("--account", help="مُعرِّفُ الحساب.")
        parser.add_argument(
            "--any-lister",
            action="store_true",
            help="أولُ مُعلِنٍ له إثباتُ ملكيةٍ في القاعدة.",
        )
        parser.add_argument("--ttl", type=int, default=3600)

    def handle(self, *args, **opts):
        # **ولا يعمل خارج التطوير.** أمرٌ يُصدِر رموزاً بلا مصادقةٍ على خادمِ
        # إنتاجٍ هو تجاوزُ تسجيلِ الدخول كلِّه.
        if not settings.DEBUG:
            raise CommandError(
                "هذا الأمرُ للتطوير وحدَه، ولا يعمل و DEBUG مُطفأ."
            )

        account = opts.get("account")
        if opts.get("any_lister"):
            with connection.cursor() as cur:
                cur.execute(
                    "select lister_id from verification.ownership_evidence"
                    " order by submitted_at limit 1"
                )
                row = cur.fetchone()
            if not row:
                raise CommandError(
                    "لا إثباتَ ملكيةٍ في القاعدة — شغّل db/seed_demo.py أولاً."
                )
            account = str(row[0])
        if not account:
            raise CommandError("مرّر --account أو --any-lister.")

        token = issue_access_token(account, ttl_seconds=opts["ttl"])
        self.stdout.write(self.style.SUCCESS(f"الحساب: {account}"))
        self.stdout.write(token)
        self.stdout.write(
            self.style.WARNING(
                "رمزٌ للتطوير. ولا يُصدَر على خادمٍ حقيقيٍّ بحال."
            )
        )
