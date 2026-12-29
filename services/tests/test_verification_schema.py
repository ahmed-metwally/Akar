"""ترحيل `verification`: أقوى حدِّ ثقةٍ في النظام إلى مخططه.

المرجع: `.scratch/07-schema-per-service/issues/04-migrate-verification-schema.md` ·
`ARCHITECTURE.md` §4 · MELK-0002 · MELK-0022.

**والتذكرةُ تنقل ولا تعيد تصميمَ شيء**: الموافقةُ بالنسخة والسحبُ بالإضافة،
وقراءةُ المستند على خطوتين والأثرُ يسبق التسليم، والتشفيرُ بمغلّف — كلُّها
منفَّذةٌ في `0005` ويحرسها `test_document_retention.py`. وهذا الطقمُ يحرس
**النقلَ** وحدَه: أن تكون في مخططها، وأن تعمل دوالُّها بعده، وأن يبقى الحدُّ
نافذاً على موضعها الجديد.
"""
import os
import psycopg2

DENIED = "42501"
TABLES = (
    "verification",
    "verification_document",
    "document_read_grant",
    "consent",
    "consent_withdrawal",
    "retention_policy",
)
FUNCTIONS = (
    "store_verification_document",
    "read_verification_document",
    "authorize_document_read",
    "active_consent_id",
    "current_retention_policy",
    "withdraw_consent",
)

ok = fail = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _connect(user, password, options=None):
    kw = {"options": options} if options else {}
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
        **kw,
    )


owner = _connect("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True


def q(sql, params=None):
    with owner.cursor() as c:
        c.execute(sql, params)
        return c.fetchall()


def val(sql, params=None):
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
            row = c.fetchone()
            return row[-1] if row else None
    except psycopg2.Error:
        owner.rollback()
        return None


print("\n=== 1. الجداول الستة ودوالُّها في مخطط verification ===")

for table in TABLES:
    here = q(
        """select n.nspname from pg_class c
           join pg_namespace n on n.oid = c.relnamespace
           where c.relname = %s and n.nspname in ('public', 'verification')""",
        (table,),
    )
    check(f"{table} في verification وحده", here == [("verification",)], str(here))

for fn in FUNCTIONS:
    here = q(
        """select n.nspname from pg_proc p
           join pg_namespace n on n.oid = p.pronamespace
           where p.proname = %s and n.nspname in ('public', 'verification')""",
        (fn,),
    )
    check(f"{fn}() في verification وحده", here == [("verification",)], str(here))


print("\n=== 2. دوالُّ الحدّ تعمل بعد النقل ===")

# **ولمَ هذا هو التحقّقُ الحاسم**: دوالُّ plpgsql تُحَلّ أسماؤها **وقتَ التنفيذ**
# لا وقتَ الإنشاء، خلافاً لدوالّ SQL. فدالّةٌ مسارُها `public` وجسمُها يقول
# `from verification` تُنشأ بلا شكوى بعد النقل، ثم تسقط عند أولِ نداءٍ حقيقي —
# أي في الإنتاج لا في البوابة. فالنداءُ هنا، لا الإنشاءُ وحدَه، هو الحارس.
U = "30000000-0000-4000-8000-000000000001"

# **ومعاملةٌ تُلغى، لا بذرةٌ تبقى.** `retention_policy_one_current_idx` يسمح بنسخةٍ
# سارية**ٍ واحدة** في القاعدة كلّها، و`test_document_retention.py` ينشئ نسخته.
# فبذرةٌ باقيةٌ من هنا تُفشل ذاك الطقمَ إن سبقته — وترتيبُ التشغيل ليس عقداً.
# والمعاملةُ تُرجع القاعدةَ كما كانت، وتكفي: الدوالُّ تقرأ ما لم يُودَع بعد ما دام
# في معاملتها.
owner.autocommit = False
try:
    with owner.cursor() as c:
        c.execute("select set_config('app.user_id', %s, false)", (U,))
        c.execute(
            """insert into identity.app_user (id, phone, given_name, father_name,
                                              grandfather_name, family_name, is_admin)
               values (%s, '+201000000301', 'صاحبُ اختبارِ ترحيلِ التحقق', 'أحمد', 'علي', 'متولي', false)
               on conflict (id) do nothing""",
            (U,),
        )
        # **ونسخةٌ تُنشأ إن لم تكن**: الفهرسُ يسمح بسارية**ٍ واحدة** في القاعدة
        # كلّها، و`test_document_retention.py` يُنشئ نسختَه ويُودعها. فالإدراجُ
        # المشروط هو ما يجعل الطقمين مستقلّين عن ترتيبِ تشغيلهما في الاتجاهين:
        # سبقَنا فنقرأ نسختَه، أو سبقناه فننشئ ونُلغي.
        c.execute(
            """insert into verification.retention_policy (version, policy_hash)
               select 'v-mig-30', 'hash-mig-30'
               where not exists (select 1 from verification.retention_policy
                                 where superseded_at is null)""")
        c.execute("select verification.current_retention_policy()")
        check("current_retention_policy() تُرجع النسخةَ السارية",
              bool(c.fetchone()[0]))
        c.execute(
            """insert into verification.consent (user_id, kind, policy_version)
               values (%s, 'document_retention',
                       verification.current_retention_policy())""",
            (U,),
        )
        c.execute("select verification.active_consent_id(%s, 'document_retention')", (U,))
        check("active_consent_id() تجد الموافقةَ القائمة", c.fetchone()[0] is not None)
except psycopg2.Error as exc:
    check("دوالُّ verification تعمل بعد النقل", False, f"{exc.pgcode}: {exc}"[:160])
finally:
    owner.rollback()
    owner.autocommit = True

# والمسارُ يذكر مخططَ الجدول: بغيره يسقط النداءُ أعلاه، وهذا يقول **لماذا**.
for fn in FUNCTIONS:
    cfg = val(
        """select coalesce(array_to_string(p.proconfig, ' '), '') from pg_proc p
           join pg_namespace n on n.oid = p.pronamespace
           where n.nspname = 'verification' and p.proname = %s""",
        (fn,),
    )
    check(f"{fn}: مسارُها يذكر verification", "verification" in (cfg or ""), cfg)


print("\n=== 3. دورُ الخدمة على مخططه، ولا يحذف ===")

svc = _connect(
    "akar_verification",
    os.environ.get("SERVICE_DB_PASSWORD", ""),
    options="-c search_path=pg_catalog",
)
svc.autocommit = True


def svc_try(sql):
    try:
        with svc.cursor() as c:
            c.execute(sql)
        return True, None
    except psycopg2.Error as exc:
        return False, exc.pgcode


# **والتوزيعُ ليس واحداً على الستة**، وهذا جوهرُ الحدّ: `verification_document`
# و`document_read_grant` موثَّقان في `0005` بـ'ACCESS: functions only'، فلا دورَ
# يملك عليهما صلاحيةً مباشرة — ولا دورُ الخدمة. المستندُ يُقرأ بدالّةٍ تُودع
# الأثرَ قبل أن تُسلّم، وصلاحيةُ قراءةٍ مباشرةٌ تجعل الأثرَ اختيارياً.
DIRECT = ("verification", "consent", "consent_withdrawal", "retention_policy")
FUNCTIONS_ONLY = ("verification_document", "document_read_grant")

for table in DIRECT:
    done, code = svc_try(f"select count(*) from verification.{table}")
    check(f"يقرأ verification.{table}", done, code or "")

for table in FUNCTIONS_ONLY:
    done, code = svc_try(f"select count(*) from verification.{table}")
    check(f"ولا يقرأ verification.{table} مباشرةً — بالدوالّ وحدها",
          not done and code == DENIED, code or "نجحت القراءة")

done, code = svc_try("delete from verification.consent where false")
check("ولا يحذف موافقةً", not done and code == DENIED, code or "نجح الحذف")

# ودورُ التطبيق لا يملك النداءَ بعد النقل: الفرعُ (س) في `0006` لا يُعفي الموروث،
# «نقلُ دالةٍ إلى مخططها نقلٌ للحدّ نفسه». ودالّةُ `security definer` تعمل بصلاحية
# مالكها، فالصلاحيةُ عليها هي الحدُّ الوحيد — لا RLS ولا صلاحيةُ جدول.
app_role = _connect(
    os.environ.get("APP_DB_USER", "akar_app"),
    os.environ.get("APP_DB_PASSWORD", ""),
    options="-c search_path=pg_catalog",
)
app_role.autocommit = True
for fn, call in (("authorize_document_read", "authorize_document_read(null)"),
                 ("current_retention_policy", "current_retention_policy()")):
    try:
        with app_role.cursor() as c:
            c.execute(f"select verification.{call}")
        denied_app = False
        code = "نجح النداء"
    except psycopg2.Error as exc:
        denied_app = exc.pgcode == DENIED
        code = exc.pgcode
    check(f"ودورُ التطبيق لا ينادي {fn}()", denied_app, code)


print("\n=== 4. الحدُّ نافذٌ على الموضع الجديد ===")

for table in DIRECT:
    rows = q(
        """select c.relrowsecurity, c.relforcerowsecurity,
                  (select count(*) from pg_policy p where p.polrelid = c.oid)
           from pg_class c join pg_namespace n on n.oid = c.relnamespace
           where n.nspname = 'verification' and c.relname = %s""",
        (table,),
    )
    row = rows[0] if rows else (None, None, 0)
    check(f"{table}: RLS نافذٌ وموجَّهٌ وبسياسة",
          bool(row[0] and row[1] and row[2] > 0), str(row))

# **والجدولان «بالدوالّ وحدها» يُحرسان بغير ذلك**، و`0005` §الفاحص يستثنيهما من
# فحص `force` وفحص «بلا سياسة» صراحةً: سياسةُ RLS تحرس دوراً **يملك** صلاحيةً على
# الجدول، وهذان لا يملكها أحدٌ عليهما. فالحارسُ هو انعدامُ الصلاحية نفسُه —
# والتحقّقُ هنا أن النقلَ لم يُنبت لأحدٍ صلاحيةً عليهما.
for table in FUNCTIONS_ONLY:
    grantees = q(
        """select distinct pg_get_userbyid(x.grantee)
           from pg_class c join pg_namespace n on n.oid = c.relnamespace
           cross join lateral aclexplode(c.relacl) x
           where n.nspname = 'verification' and c.relname = %s
             and pg_get_userbyid(x.grantee) <> c.relowner::regrole::text""",
        (table,),
    )
    check(f"{table}: لا صلاحيةَ لأحدٍ عليه بعد النقل", grantees == [], str(grantees))
    enabled = val(
        """select c.relrowsecurity from pg_class c
           join pg_namespace n on n.oid = c.relnamespace
           where n.nspname = 'verification' and c.relname = %s""",
        (table,),
    )
    check(f"{table}: وRLS مُفعَّلٌ عليه رغم ذلك", enabled is True, str(enabled))

check(
    "والفاحصُ لا يرصد خللاً",
    q("select count(*) from rls_enforcement_problems()")[0][0] == 0,
    str(q("select * from rls_enforcement_problems()")),
)

# ═══ صلاحيةُ المراجِع حلّت محلَّ صلاحية الإدارة — والحارسُ يحرس ما صار قائماً ═══
#
# كان هنا تأكيدٌ أن `app_is_reviewer` **غيرُ موجودة**، ونصُّه «استبدالُها تذكرةٌ
# أخرى (14)». ونُفِّذت تذكرةُ 14: `db/migrations/0009_named_reviewer.sql` تُنشئ
# الدالّةَ، وعليها تقوم سياساتُ `verification` ودالّةُ القرار نفسُها.
#
# **فبقاءُ التأكيد كما كان يجعله يحرس حالةً انتهت**: أحمرُ لا يدلّ على عطب،
# والحمرةُ التي لا تدلّ تصير عاديةً فتختفي فيها حمرةٌ حقيقيةٌ يوماً.
#
# **ولا يُقلب التأكيدُ ليمرّ — بل يُستبدل**: يسقط تأكيدُ الغياب، ويحلّ محلَّه
# ثلاثةٌ تحرس نفسَ الحدّ بعد أن صار قائماً. فلا يُستبدل الأحمرُ بفراغ.

check(
    "app_is_reviewer() موجودةٌ — تذكرةُ 14 نُفِّذت",
    val("select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
        " where p.proname = 'app_is_reviewer'") >= 1,
)
check(
    "وسياساتُ verification تحرس بها لا بصلاحية الإدارة",
    val("select count(*) from pg_policies"
        " where schemaname = 'verification' and qual ilike '%app_is_reviewer%'") >= 2,
    str(val("select count(*) from pg_policies where schemaname = 'verification'"
            " and qual ilike '%app_is_reviewer%'")),
)
# ثلاثُ سياساتٍ في هذا المخطط تحرس بـ`app_is_admin()` **بقصد**، وتُسمّى هنا
# استثناءً مكتوباً لا تُستبعد صامتةً: `verification_read` (سجلُّ تحقق الهوية:
# الحالةُ والمستوى والمراجِع) · `consent_read` · `consent_withdrawal_read`.
# **ولا واحدةَ منها على مستند** — و`0009` ينصّ أن صلاحيةَ الإدارة تبقى للإيقاف
# والحظر وحلّ البلاغ. فالمحروسُ بالمراجِع هو المستنداتُ والأدلةُ وطابورُها.
ADMIN_BY_DESIGN = {"verification_read", "consent_read", "consent_withdrawal_read"}
admin_policies = {r[0] for r in q(
    "select policyname from pg_policies where schemaname = 'verification'"
    " and (coalesce(qual,'') || coalesce(with_check,'')) ilike '%app_is_admin%'")}
check(
    "ولا سياسةَ على الأدلة تحرس بـapp_is_admin() خارج الثلاثِ المقصودة",
    admin_policies <= ADMIN_BY_DESIGN,
    str(sorted(admin_policies - ADMIN_BY_DESIGN)),
)

# ═══ وبوّابةُ المستند نفسُها — وهي ما لم يكن أحدٌ يحرسه ═══
# `authorize_document_read` هي المنفذُ الوحيد: `verification_document` بلا سياسةِ
# RLS أصلاً، و`revoke all` عن دور التطبيق، و«functions only». فحارسُها هو الحدّ.
# وكانت تحرس بـ`app_is_admin()` حتى `verification/0007` خلافاً لما أعلنه `0009` —
# والفهرسُ الفريدُ على `is_reviewer` يمنع أكثرَ من واحد، و`is_admin` بلا قيد.
_auth_src = val("select p.prosrc from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
                " where n.nspname = 'verification' and p.proname = 'authorize_document_read'") or ""
check(
    "authorize_document_read تحرس بـapp_is_reviewer()",
    "app_is_reviewer" in _auth_src,
)
check(
    "ولا تحرس بـapp_is_admin() — الإدارةُ ليست المراجعة (MELK-0002)",
    "app_is_admin" not in _auth_src,
)
# **ولا نسخةَ دخيلةٌ في `public`**: صياغةٌ أولى غيرُ مؤهَّلةٍ أنشأتها هناك بدل أن
# تستبدل الأصل، فبقيت الثغرةُ مفتوحةً وظُنّت مُغلَقة. وهي بمسارٍ خاطئ فتسقط عند أول
# نداء، **لكنها تُقدَّم على الأصل لمن مسارُه `public` أولاً**.
check(
    "ولا نسخةَ ثانيةٌ منها في public",
    val("select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
        " where n.nspname = 'public' and p.proname = 'authorize_document_read'") == 0,
)
check(
    "ودالّةُ القرار نفسُها تسأل app_is_reviewer()",
    val("select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace"
        " where n.nspname = 'verification' and p.prokind = 'f'"
        " and p.prosrc ilike '%app_is_reviewer%'") >= 1,
)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
