"""حلقةُ الاستدراك: قراراتٌ مقبولةٌ لم تصل `listings` بعد.

**وهي ما يجعل الـ saga صحيحة.** الكتابتان في خدمتين، فبينهما نافذةٌ تسقط فيها
الشبكة — وبغير هذه الحلقة يبقى إعلانٌ قُبل إثباتُه غيرَ منشورٍ إلى الأبد ولا
شيءَ يقول. وتُنادى من مُجدوِل، وإعادةُ النداء آمنة: النشرُ إيدمبوتنت.
"""
from django.core.management.base import BaseCommand

from _shared.db_identity import db_identity
from _shared.service_client import DownstreamError
from verification.api import review
from verification.api.listings_client import record_ownership_proof


class Command(BaseCommand):
    help = "ينقل القراراتِ المقبولةَ التي لم تصل الإعلاناتِ بعد."

    def add_arguments(self, parser):
        parser.add_argument("--actor-id", required=True,
                            help="هويةُ التشغيل — تُضبط على الاتصال.")
        parser.add_argument("--limit", type=int, default=100)

    def handle(self, *args, **options):
        actor = options["actor_id"]
        with db_identity(actor, "verification"):
            pending = review.unprojected(options["limit"])

        if not pending:
            self.stdout.write("لا قرارَ ينتظر النقل.")
            return

        moved = stuck = 0
        for row in pending:
            try:
                result = record_ownership_proof(row.lister_id, row.property_id, row.id)
            except DownstreamError as exc:
                stuck += 1
                self.stderr.write(f"  لم يصل {row.id}: {exc}")
                continue
            with db_identity(actor, "verification"):
                review.mark_projected(row.id)
            moved += 1
            for item in result.get("published", []):
                self.stdout.write(f"  نُشر {item['reference']} ({item['listing_id']})")

        self.stdout.write(f"نُقل {moved} · تعذّر {stuck} من {len(pending)}.")
