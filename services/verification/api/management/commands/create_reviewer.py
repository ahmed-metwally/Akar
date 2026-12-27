"""بياناتُ دخولِ المراجِع — ولا مسارَ آخرَ لإنشائها.

**ولا تسجيلَ ذاتياً ولا دعوةً بالبريد**: المراجِعُ واحدٌ مسمّى، وكلُّ بابِ
إنشاءٍ عن بُعدٍ هو بابُ دخولٍ إلى مستنداتِ الناس. فالإنشاءُ من الصَّدَفة على
الخادم، بيدِ من يملكها.

**وهذا الأمرُ لا يُنشئ مراجِعاً.** الهويةُ وسمٌ في `identity.app_user.is_reviewer`
بقيدٍ يمنع أكثرَ من واحد (MELK-0002)، ووسمُها شأنُ `identity` لا هذه الخدمة.
وما يفعله هذا الأمرُ تعليقُ بياناتِ دخولٍ على ذلك الوسم. فإن لم يُوسَم أحدٌ بعدُ
توقّف وقال ذلك، ولم يخترع هويةً ثانية.

    python manage.py create_reviewer --login huda

وتُطبع كلمةُ السرِّ وسرُّ التطبيق **مرةً واحدةً** ولا يُخزَّن أولُهما نصّاً.
"""
import secrets
import string

from django.core.management.base import BaseCommand, CommandError
from django.db import connection

from _shared.db_identity import db_identity
from verification.api import totp

ALPHABET = string.ascii_letters + string.digits + "!@#$%^&*-_=+"


class Command(BaseCommand):
    help = "يُعلِّق بياناتِ دخولٍ على المراجِع المسمّى، ويطبع سرَّيه مرةً واحدة."

    def add_arguments(self, parser):
        parser.add_argument(
            "--login", required=True, help="اسمُ الدخول (صغيرُ الحروف)."
        )
        parser.add_argument(
            "--app-user-id",
            help="هويةُ المراجِع صراحةً. والافتراضُ قراءتُها من الوسم نفسِه.",
        )
        parser.add_argument(
            "--password",
            help="اتركها فارغةً ليُولَّد سرٌّ قويٌّ عشوائي — وهو الأفضل.",
        )

    def handle(self, *args, **opts):
        login = opts["login"].strip().lower()
        if not 3 <= len(login) <= 64:
            raise CommandError("اسمُ الدخول بين ٣ و٦٤ حرفاً.")

        password = opts.get("password") or "".join(
            secrets.choice(ALPHABET) for _ in range(20)
        )
        secret = totp.new_secret()

        with db_identity("system", "verification"):
            with connection.cursor() as cur:
                app_user_id = opts.get("app_user_id")
                if not app_user_id:
                    cur.execute("select verification.named_reviewer_id()")
                    app_user_id = (cur.fetchone() or [None])[0]
                if not app_user_id:
                    raise CommandError(
                        "لا مراجِعَ مسمّى بعد. يُوسَم المستخدمُ أولاً في "
                        "identity.app_user.is_reviewer (هجرةُ المنصة 0009)، "
                        "ثم يُعاد هذا الأمر."
                    )
                # ودالّةُ القاعدة تُعيد اشتراطَ الوسم: تمريرُ مُعرِّفٍ بـ
                # `--app-user-id` لا يتخطّاه.
                cur.execute(
                    "select verification.reviewer_upsert(%s, %s, %s, %s)",
                    [str(app_user_id), login, totp.hash_password(password), secret],
                )

        self.stdout.write(self.style.SUCCESS(f"بياناتُ الدخول: {login}"))
        self.stdout.write(f"هويةُ المراجِع : {app_user_id}")
        self.stdout.write(f"كلمةُ السرّ    : {password}")
        self.stdout.write(f"سرُّ التطبيق   : {secret}")
        self.stdout.write(f"رابطُ الإضافة  : {totp.provisioning_uri(secret, login)}")
        self.stdout.write(
            self.style.WARNING(
                "تُنسخ الآن ولا تُطبع ثانيةً: كلمةُ السرِّ مخزَّنةٌ هاشاً."
            )
        )
