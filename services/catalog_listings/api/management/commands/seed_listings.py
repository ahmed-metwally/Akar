"""إدخالُ دفعةِ إعلاناتٍ من ملفِّ JSON في عمليةٍ واحدة. للتطوير وحدَه.

    python catalog_listings/manage.py seed_listings --admin-id <uuid> --batch f.json

**ولمَ أمرٌ ثانٍ ولدينا `enter_listing`؟** لأن بذرَ كلِّ مراكز مصر يعني
مئاتِ الإعلانات، وإقلاعُ Django لكلِّ واحدٍ منها يجعل البذرةَ ربعَ ساعة.
وهذا الأمرُ يُقلع مرةً ويكتب الكلّ.

**ولا يُكرّر منطقَ الكتابة**: يستدعي `_write` من `enter_listing` بعينه،
ويحلّ العقدةَ بـ`resolve_area` نفسِها. فما يُكتب هنا يُكتب هناك حرفاً بحرف —
والقيودُ والمعاملتان والإسقاطُ كلُّها على حالها. **ولا يَنشر** كذلك: الصفوفُ
تخرج `draft` تنتظر دليلاً ومراجعة.

**ولا يقف عند أولِ سقوط**: صفٌّ يسقط يُسجَّل ويُمضى، فبذرةٌ من ستمئة صفٍّ
لا يُبطلها مركزٌ واحدٌ بلا إحداثيّات.
"""
import json
from decimal import Decimal

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from catalog_listings.api.read import PROPERTY_TYPES
from catalog_listings.api.management.commands.enter_listing import (
    Command as EnterListing,
    resolve_area,
    _uuid,
)

OPTIONAL = ("rooms", "bathrooms", "finishing", "floor")


class Command(BaseCommand):
    help = "يُدخل دفعةَ إعلاناتٍ من ملفِّ JSON في عمليةٍ واحدة. للتطوير وحدَه."

    def add_arguments(self, parser):
        parser.add_argument("--admin-id", required=True,
                            help="معرّفُ حساب المُدخِل، يُسجَّل أثراً على كل صفّ.")
        parser.add_argument("--batch", required=True,
                            help="ملفُّ JSON: مصفوفةُ كائناتٍ، كلٌّ منها إعلان.")

    def handle(self, *args, **options):
        admin_id = _uuid(options["admin_id"], "معرّفُ المُدخِل")
        with open(options["batch"], encoding="utf-8") as fh:
            rows = json.load(fh)
        if not isinstance(rows, list):
            raise CommandError("الملفُّ ليس مصفوفة.")

        writer = EnterListing()
        now = timezone.now()
        made = 0
        failed = []

        for i, row in enumerate(rows, 1):
            try:
                opts = dict(row)
                opts["area"] = Decimal(str(row["area"]))
                opts["price"] = Decimal(str(row["price"]))
                opts.setdefault("area_unit", "sqm")
                opts.setdefault("note", "بذرةُ عرضٍ محلّية")
                for key in OPTIONAL:
                    opts.setdefault(key, None)
                if opts["type"] not in PROPERTY_TYPES:
                    raise CommandError(f"نوعٌ خارج معجم القاعدة: {opts['type']}")
                owner_id = _uuid(row["owner_id"], "معرّفُ المالك")
                if owner_id == admin_id:
                    raise CommandError("المُدخِلُ والمالكُ حسابٌ واحد.")
                opts["markaz"], opts["_ancestors"] = resolve_area(opts["area_id"])
                writer._write(admin_id, owner_id, now, opts)
                made += 1
            except Exception as exc:                      # noqa: BLE001
                failed.append(f"[{i}] {row.get('area_id', '?')}: {exc}"[:180])

        for line in failed[:20]:
            self.stderr.write(line)
        if len(failed) > 20:
            self.stderr.write(f"... و{len(failed) - 20} سقوطاً آخر")
        self.stdout.write(f"أُدخل: {made} · سقط: {len(failed)}")
