"""هويةُ المراجِع في مخطط `verification` — #40 · MELK-0002 · MELK-0023.

**والمراجِعُ شخصٌ واحدٌ مسمّى، لا صفةٌ منطقيةٌ تُمنح.** `app_is_admin()` صلاحيةٌ
يملكها كلُّ إداري، وMELK-0002 يحصر المراجِع في شخصٍ واحد. فقراءةُ مستندٍ
بصلاحية `is_admin` تعني أن **أيَّ** إداريٍّ يقرأ مستندات آلاف المصريين.

**ولا تقرأ `verification` جدولاً تملكه `identity`**: لو قرأته لصار أقوى حدِّ
ثقةٍ في النظام معتمداً على عبورِ حدّ.
"""
import os
import psycopg2

RAISED = "P0001"
DENIED = "42501"
REVIEWER_KEY = "reviewer_user_id"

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
        user=user, password=password,
        dbname=os.environ.get("DB_NAME", "akar"), **kw,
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


def raises(sql, params=None):
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
        return None
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode


REVIEWER = "40000000-0000-4000-8000-00000000000a"
ADMIN = "40000000-0000-4000-8000-00000000000b"
PERSON = "40000000-0000-4000-8000-00000000000c"
MIGRATION_ACTOR = "00000000-0000-4000-8000-000000000000"

with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user (id, phone, display_name, is_admin) values
             (%s, '+201000000401', 'المراجِعُ المسمّى', true),
             (%s, '+201000000402', 'إداريٌّ ليس مراجِعاً', true),
             (%s, '+201000000403', 'صاحبُ المستند', false)
           on conflict (id) do nothing""", (REVIEWER, ADMIN, PERSON))


print("\n=== 1. الهويةُ قيمةٌ في verification، لا صفٌّ ولا جدولٌ مشترك ===")

check("verification.reviewer_id() موجودة",
      val("""select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname = 'verification' and p.proname = 'reviewer_id'""") == 1)
check("verification.app_is_reviewer() موجودة",
      val("""select count(*) from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname = 'verification' and p.proname = 'app_is_reviewer'""") == 1)

# **ولا جدولَ مراجِعين**: شخصٌ واحدٌ مسمّى لا يحتاج جدولاً، وجدولٌ يحتمل صفّين
# يحتمل مراجِعَين — فالقيدُ بنيويٌّ لا تحقّقٌ في الكود: مفتاحٌ واحدٌ قيمتُه واحدة.
check("ولا جدولَ مراجِعين يحتمل أكثرَ من واحد",
      val("""select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'verification'
               and c.relname in ('reviewer', 'reviewers', 'reviewer_assignment')""") == 0)

# ولا تقرأ هويةُ المراجِع جدولاً تملكه `identity`.
src = val("""select prosrc from pg_proc p join pg_namespace n on n.oid = p.pronamespace
             where n.nspname = 'verification' and p.proname = 'app_is_reviewer'""") or ""
check("ولا تقرأ identity.app_user", "identity." not in src, src[:120])
src_id = val("""select prosrc from pg_proc p join pg_namespace n on n.oid = p.pronamespace
                where n.nspname = 'verification' and p.proname = 'reviewer_id'""") or ""
check("ولا reviewer_id كذلك", "identity." not in src_id, src_id[:120])


print("\n=== 2. وغيابُ المفتاح يفشل بصوت ===")

with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (MIGRATION_ACTOR,))
    c.execute("delete from verification.setting where key = %s", (REVIEWER_KEY,))
check("بلا مفتاحٍ، reviewer_id() ترفع خطأً",
      raises("select verification.reviewer_id()") == RAISED)
check("وapp_is_reviewer() ترفعه كذلك، لا تُرجع false",
      raises("select verification.app_is_reviewer()") == RAISED)

with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (MIGRATION_ACTOR,))
    c.execute(
        """insert into verification.setting (key, value, updated_by)
           values (%s, %s, %s)
           on conflict (key) do update set value = excluded.value""",
        (REVIEWER_KEY, REVIEWER, MIGRATION_ACTOR))
check("وبعد ضبطه تُرجع المراجِع",
      str(val("select verification.reviewer_id()")) == REVIEWER)


print("\n=== 3. وإداريٌّ ليس مراجِعاً لا يقرأ مستنداً ===")

VER = "40000000-0000-4000-8000-00000000001a"
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (PERSON,))
    c.execute(
        """insert into verification.verification (id, user_id, level, document_hash)
           values (%s, %s, 'utility_bill', 'h-40') on conflict (id) do nothing""", (VER, PERSON))
    # **ونسخةٌ تُنشأ إن لم تكن.** الفهرسُ يسمح بساريةٍ واحدةٍ في القاعدة كلّها،
    # فالإدراجُ مشروطٌ هنا — ولا تُحذف عند الخروج: مستندٌ يشير إلى موافقةٍ تشير
    # إليها، وحذفُها يعني حذفَ مستندٍ، وهو ما تفعله مهمةُ الاحتفاظ لا طقمُ
    # اختبار. والاستقلالُ عن الترتيب يأتي من الطرف الآخر: `test_document_retention`
    # يَنسخ ما هو سارٍ قبل أن يُنشئ نسختَه، فلا يصطدم بما تركه غيرُه.
    c.execute(
        """insert into verification.retention_policy (version, policy_hash)
           select 'v-40', 'hash-40'
           where not exists (select 1 from verification.retention_policy
                             where superseded_at is null)
           returning version""")
    c.execute(
        """insert into verification.consent (user_id, kind, policy_version)
           select %s, 'document_retention', verification.current_retention_policy()
           where not exists (select 1 from verification.consent
                             where user_id = %s and kind = 'document_retention')""",
        (PERSON, PERSON))
    c.execute(
        """select verification.store_verification_document(
             %s, 'national_id_front', 'minio/doc-40', 'ch-40',
             %s, 'kms/key-40', 2048)""", (VER, psycopg2.Binary(b"wrapped-40")))
    DOC = c.fetchone()[0]

check("صاحبُ المستند يأذن لنفسه",
      val("select set_config('app.user_id', %s, false), verification.authorize_document_read(%s)",
          (PERSON, DOC)) is not None)

# **وهذه هي الحالةُ التي تقوم عليها التذكرة.** قبلها كان `app_is_admin()` يكفي،
# وهو صفةٌ يملكها كلُّ إداري — فكلُّ إداريٍّ يقرأ مستندات الناس.
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (ADMIN,))
code = raises("select verification.authorize_document_read(%s)", (DOC,))
check("وإداريٌّ ليس مراجِعاً يُرفض بصوت", code == RAISED, str(code))

check("والمراجِعُ يأذن",
      val("select set_config('app.user_id', %s, false), verification.authorize_document_read(%s)",
          (REVIEWER, DOC)) is not None)


print("\n=== 4. ولا إذنَ بغير أثرٍ في نفس العملية ===")

before = val("select count(*) from verification.document_read_grant where document_id = %s", (DOC,))
ev_before = val("select count(*) from event where type = 'document.read_authorized'")
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (REVIEWER,))
    c.execute("select verification.authorize_document_read(%s)", (DOC,))
after = val("select count(*) from verification.document_read_grant where document_id = %s", (DOC,))
ev_after = val("select count(*) from event where type = 'document.read_authorized'")
check("كلُّ إذنٍ يكتب صفَّ إذنٍ وأثراً", after == before + 1 and ev_after == ev_before + 1,
      f"{before}→{after} · {ev_before}→{ev_after}")

check("والأثرُ يقول إنه قراءةُ غيرِ المالك",
      val("""select (payload->>'as_admin')::boolean from event
             where type = 'document.read_authorized' order by id desc limit 1""") is True)


print("\n=== 5. وapp_is_admin() باقيةٌ لما ليس مستنداً ===")

# الموافقةُ سجلُّ المستخدم لا مستندٌ سرّي، فتبقى على صلاحية الإدارة — والتذكرة
# تنصّ على ذلك: «باقيةٌ لما ليس مستنداً ولا صفّ مراجعة».
pol = val("""select pg_get_expr(p.polqual, p.polrelid) from pg_policy p
             join pg_class c on c.oid = p.polrelid
             join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'verification' and c.relname = 'consent'""") or ""
check("سياسةُ consent على app_is_admin", "app_is_admin" in pol, pol[:100])

pol_v = val("""select pg_get_expr(p.polqual, p.polrelid) from pg_policy p
               join pg_class c on c.oid = p.polrelid
               join pg_namespace n on n.oid = c.relnamespace
               where n.nspname = 'verification' and c.relname = 'verification'""") or ""
check("وسياسةُ صفّ التحقق على صلاحية المراجِع", "app_is_reviewer" in pol_v, pol_v[:120])
check("ولا app_is_admin فيها", "app_is_admin" not in pol_v, pol_v[:120])

# **والقراءةُ تُجرَّب بدورٍ غير مالك، وإلا كانت كلُّ سياسةٍ بلا أثرٍ في صمت**
# (ADR-0005 قرار 3): دورُ `postgres` يملك `rolbypassrls`، فيرى كلَّ صفٍّ مهما
# كانت السياسة — واختبارٌ يقرأ به يُجيز نظاماً بلا حدٍّ أصلاً.
svc = _connect("akar_verification", os.environ.get("SERVICE_DB_PASSWORD", ""),
               options="-c search_path=pg_catalog")
svc.autocommit = True


def svc_count(actor):
    with svc.cursor() as c:
        c.execute("select set_config('app.user_id', %s, false)", (actor,))
        c.execute("select count(*) from verification.verification where id = %s", (VER,))
        return c.fetchone()[0]


check("وإداريٌّ ليس مراجِعاً لا يرى صفَّ تحققِ غيرِه", svc_count(ADMIN) == 0,
      str(svc_count(ADMIN)))
check("والمراجِعُ يراه", svc_count(REVIEWER) == 1, str(svc_count(REVIEWER)))
check("وصاحبُه يراه", svc_count(PERSON) == 1, str(svc_count(PERSON)))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
