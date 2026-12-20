"""يُصحِّح `public_listing_count` حيث انحرف عن الإعلانات المنشورة.

**والانحرافُ ليس احتمالاً نظرياً**: العدُّ يُكتب على اتصال `catalog` والنشرُ
على اتصال `listings`، ولا معاملةَ تجمعهما (MELK-0022). فخطوةٌ تسقط بين
الاثنتين تترك عقاراً بعدٍّ خاطئ — وعدٌّ ناقصٌ يُخفي عقاراً من القراءة، وعدٌّ
زائدٌ يُبقيه مقروءاً بلا إعلان. والأول يُفقد إعلاناً دفع صاحبُه ثمنَه.
"""
from django.core.management.base import BaseCommand

from catalog_listings.api import publish


class Command(BaseCommand):
    help = "يُصحِّح الإسقاطَ المحلي لعدد الإعلانات المنشورة."

    def add_arguments(self, parser):
        parser.add_argument("--actor-id", required=True)
        parser.add_argument("--limit", type=int, default=500)

    def handle(self, *args, **options):
        fixed = publish.reconcile_counts(options["actor_id"], options["limit"])
        if not fixed:
            self.stdout.write("الإسقاطُ مطابق: لا تصحيح.")
            return
        for item in fixed:
            self.stdout.write(
                f"  {item['property_id']}: {item['was']} ⇐ {item['now']}"
            )
        self.stdout.write(f"صُحِّح {len(fixed)} عقاراً.")
