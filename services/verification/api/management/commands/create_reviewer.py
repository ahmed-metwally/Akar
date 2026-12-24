"""إنشاءُ مراجِع — ولا مسارَ آخرَ لإنشائه.

**ولا تسجيلَ ذاتياً ولا دعوةً بالبريد**: المراجِعون قلّةٌ تُعرف بالاسم، وكلُّ
بابِ إنشاءٍ عن بُعدٍ هو بابُ دخولٍ إلى مستنداتِ الناس. فالإنشاءُ من الصَّدَفة
على الخادم، بيدِ من يملكها.

    python manage.py create_reviewer --username huda

وتُطبع كلمةُ السرِّ وسرُّ التطبيق **مرةً واحدةً** ولا يُخزَّن أولُهما نصّاً.
"""
import secrets
import string

from django.core.management.base import BaseCommand, CommandError

from verification.api import totp
from verification.api.models import Reviewer
from _shared.db_identity import db_identity

ALPHABET = string.ascii_letters + string.digits + "!@#$%^&*-_=+"


class Command(BaseCommand):
    help = "ينشئ مراجِعاً جديداً ويطبع كلمةَ سرِّه وسرَّ تطبيق المصادقة."

    def add_arguments(self, parser):
        parser.add_argument("--username", required=True)
        parser.add_argument(
            "--password",
            help="اتركها فارغةً ليُولَّد سرٌّ قويٌّ عشوائي — وهو الأفضل.",
        )

    def handle(self, *args, **opts):
        username = opts["username"].strip().lower()
        if not 3 <= len(username) <= 64:
            raise CommandError("اسمُ الدخول بين ٣ و٦٤ حرفاً.")

        password = opts.get("password") or "".join(
            secrets.choice(ALPHABET) for _ in range(20)
        )
        secret = totp.new_secret()

        with db_identity("system", "verification"):
            if Reviewer.objects.filter(username=username).exists():
                raise CommandError(f"المراجِعُ «{username}» موجودٌ سلفاً.")
            Reviewer.objects.create(
                username=username,
                password_hash=totp.hash_password(password),
                totp_secret=secret,
            )

        self.stdout.write(self.style.SUCCESS(f"أُنشئ المراجِع: {username}"))
        self.stdout.write(f"كلمةُ السرّ : {password}")
        self.stdout.write(f"سرُّ التطبيق: {secret}")
        self.stdout.write(f"رابطُ الإضافة: {totp.provisioning_uri(secret, username)}")
        self.stdout.write(
            self.style.WARNING(
                "تُنسخ الآن ولا تُطبع ثانيةً: كلمةُ السرِّ مخزَّنةٌ هاشاً."
            )
        )
