"""لا هجراتِ Django في أيِّ خدمة — المخطَّطُ يملكه `db/apply.sh` وحدَه.

**والتحذيرُ الذي تمسكه هذه الحالة**:

    You have 14 unapplied migration(s) … for app(s): auth, contenttypes.
    Run 'python manage.py migrate' to apply them.

يطبعه `runserver` عند كل إقلاع. **وتشغيلُ ما يطلبه مستحيلٌ بقصد**: دورُ الخدمة
لا يملك `CREATE` على أيِّ مخطَّط (`revoke create on schema catalog from
akar_catalog`)، فـ`manage.py migrate` يسقط قبل أن يبدأ:

    MigrationSchemaMissing: Unable to create the django_migrations table
    (permission denied for schema pg_catalog)

فالتحذيرُ يطلب ما يمنعه التصميم، **وهذا أسوأُ من كونه ضوضاء**: مهندسٌ جديدٌ
يُصدِّقه فيُشغِّله بدور الهجرة ليُسكِته، فتظهر 14 جدولاً لا يقرؤها أحدٌ في
`public` — ويصير المخطَّطُ عند مصدرين لا مصدرٍ واحد، وهو بعينه ما تمنعه
MELK-0022.

**وجداولُ `auth` غيرُ مستعملةٍ أصلاً**: المصادقةُ فارغة
(`DEFAULT_AUTHENTICATION_CLASSES: []`) والهويةُ تُضبط على الاتصال
(`app.user_id`)، و`UNAUTHENTICATED_USER: None`. فالتطبيقان مُثبَّتان لأن DRF
يستوردهما، لا لأن جداولَهما تُقرأ.

فالعلاج: `MIGRATION_MODULES` تقول لـDjango إنهما بلا هجرات — **لا جدولَ
يُنشَأ، ولا تحذيرَ يُطبَع، ولا سلوكَ يتغيّر**.
"""
import importlib
import os
import sys

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


HERE = os.path.dirname(os.path.abspath(__file__))
SERVICES = os.path.join(HERE, "..")

# كلُّ خدمةٍ لها إعداداتُها، وتُفحص في عمليةٍ مستقلة: `django.setup()` عالميٌّ
# ولا يُعاد في نفس العملية لخدمةٍ ثانية.
UNITS = [d for d in sorted(os.listdir(SERVICES))
         if os.path.isdir(os.path.join(SERVICES, d, "config"))
         and os.path.exists(os.path.join(SERVICES, d, "manage.py"))]


def plan_for(unit):
    """خطةُ الهجرة كما يحسبها `runserver` نفسُه، في عمليةٍ مستقلة."""
    import json
    import subprocess

    code = (
        "import os,sys,django,json;"
        "os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings');"
        "os.environ.setdefault('DJANGO_SECRET_KEY','test-only');"
        "django.setup();"
        "from django.db import connections;"
        "from django.db.migrations.executor import MigrationExecutor;"
        # هذا بعينه ما يستدعيه `runserver` في `check_migrations()`.
        "ex=MigrationExecutor(connections['default']);"
        "print('PLAN='+json.dumps([f'{a}.{n}' for a,n in "
        "[(m.app_label,m.name) for m,_ in ex.migration_plan(ex.loader.graph.leaf_nodes())]]))"
    )
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(
        [os.path.abspath(SERVICES), os.path.abspath(os.path.join(SERVICES, unit))]
    )
    r = subprocess.run([sys.executable, "-c", code], cwd=os.path.join(SERVICES, unit),
                       capture_output=True, text=True, env=env, timeout=120)
    for line in r.stdout.splitlines():
        if line.startswith("PLAN="):
            return json.loads(line[5:])
    # **وحدةٌ بلا قاعدة ليست فشلاً**: البوّابةُ وسيطٌ محض، لا `ENGINE` ولا
    # مخطَّط — فلا خطةَ هجرةٍ لها أصلاً، و`runserver` لا يطبع التحذير عندها.
    if "ENGINE" in r.stderr:
        return []
    return ["<فشل الفحص>"] + (r.stderr.strip().splitlines()[-1:] or [])


print("\n=== لا هجرةَ معلَّقةً في أيِّ خدمة ===")
print(f"  (الوحدات: {', '.join(UNITS)})")

for unit in UNITS:
    plan = plan_for(unit)
    check(f"{unit}: خطةُ الهجرة فارغة", plan == [], f"معلَّق: {plan[:4]}")

print("\n=== والسببُ مكتوبٌ حيث يُقرأ ===")

base = open(os.path.join(SERVICES, "_shared", "settings_base.py"), encoding="utf-8").read()
check("`MIGRATION_MODULES` موجودة في الإعدادات المشتركة", "MIGRATION_MODULES" in base)
check("وتشمل `auth` و`contenttypes`",
      '"auth": None' in base and '"contenttypes": None' in base)
# التعليقُ الذي يسبقها يجب أن يسمّي مالكَ المخطَّط، وإلا قرأها قارئٌ لاحقٌ
# إسكاتاً لتحذيرٍ مزعجٍ فحذفها.
_before = base.split("MIGRATION_MODULES")[0]
_comment = _before[_before.rindex("],") :]
check("ومعها تعليقٌ يقول لماذا، لا سطرٌ عارٍ", "db/apply.sh" in _comment,
      f"آخرُ {len(_comment)} حرفاً قبلها لا تذكر db/apply.sh")

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
