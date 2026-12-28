"""اختبارات ADR-0007 على قاعدة حقيقية بالسياسات والصلاحيات الفعلية.

يفحص ثلاثة أمور لا تكفي فيها قراءة الكود:
  1. أن الأثر مُودَع قبل أن يُسلَّم المستند — حتى مع rollback.
  2. أن الموافقة مربوطة بالنسخة السارية لا بأي موافقة سابقة.
  3. أن دور التطبيق لا يملك أي منفذ مباشر على الجداول الحسّاسة.
"""
import os, sys, uuid, psycopg2

ok = fail = 0

def check(name, cond, extra=""):
    global ok, fail
    if cond: ok += 1; print(f"  PASS  {name}")
    else:    fail += 1; print(f"  FAIL  {name} {extra}")

def raises(fn, fragment="", sqlstate=None):
    """sqlstate أدقّ من نص الرسالة: نص الخطأ يتغيّر بلغة الخادم."""
    try:
        fn()
    except psycopg2.Error as e:
        if sqlstate is not None:
            return e.pgcode == sqlstate
        return fragment in str(e) or fragment == ""
    return False

DENIED = "42501"   # insufficient_privilege

def conn(user, password):
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=user, password=password,
    )
    return c

owner = conn("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True
app = conn(os.environ["APP_DB_USER"], os.environ["APP_DB_PASSWORD"])
# ودورُ الخدمة: بعد تذكرة 04 صار مسارُ المستندات في مخطط `verification`، ومنحُ
# النداء لدوره هو — و`0006` الفرع (س) لا يُعفي الموروثَ هنا بقصد: «نقلُ دالةٍ إلى
# مخططها نقلٌ للحدّ نفسه». فما كان يُنادى بدور التطبيق يُنادى به، وبقي دورُ
# التطبيق مفحوصاً أدناه على أنه لا يملك منفذاً — صار لا يملك النداءَ كذلك.
svc = conn("akar_verification", os.environ["SERVICE_DB_PASSWORD"])

U_OWNER = str(uuid.uuid4())
U_OTHER = str(uuid.uuid4())
U_ADMIN = str(uuid.uuid4())
U_REVIEWER = str(uuid.uuid4())
V_ID    = str(uuid.uuid4())
SUF     = uuid.uuid4().hex[:8]

# ── تهيئة بدور المالك: RLS يمنع الدور التطبيقي من إنشاء غير صفه ──
with owner.cursor() as c:
    # الأجزاءُ الأربعة لا `display_name`: صار مُشتقّاً بـ0003، فلا يُكتب بيد.
    c.execute("""insert into identity.app_user
        (id, phone, given_name, father_name, grandfather_name, family_name, is_admin) values
        (%s, %s, 'مالك', 'أحمد', 'علي', 'متولي', false),
        (%s, %s, 'آخر', 'أحمد', 'علي', 'متولي', false),
        (%s, %s, 'إدارة', 'أحمد', 'علي', 'متولي', true),
        (%s, %s, 'مراجِع', 'أحمد', 'علي', 'متولي', false)""",
        (U_OWNER, f"+2010{SUF}1", U_OTHER, f"+2010{SUF}2", U_ADMIN, f"+2010{SUF}3",
         U_REVIEWER, f"+2010{SUF}4"))
    # المراجِعُ واحدٌ على الأكثر (`app_user_one_reviewer_idx`)، فيُفرَّغ الوسمُ قبل وسمِه.
    c.execute("update identity.app_user set is_reviewer = false where is_reviewer")
    c.execute("update identity.app_user set is_reviewer = true where id = %s", (U_REVIEWER,))
    c.execute("""insert into verification.verification (id, user_id, level, document_hash)
                 values (%s, %s, 'utility_bill', %s)""",
              (V_ID, U_OWNER, f"h-{SUF}"))
    # **الطقمُ كان يعمل مرةً واحدةً على كل قاعدة**: `retention_policy_one_current_idx`
    # يسمح بنسخةٍ ساريةٍ واحدة، والطقمُ يترك `v2-{SUF}` ساريةً في آخره — فثاني
    # تشغيلٍ يسقط بـ`duplicate key` قبل أول تأكيد. ونسخُ النسخةِ السارية يجعله
    # آمنَ التكرار، ولا أثرَ له على قاعدةٍ نظيفة.
    c.execute("update verification.retention_policy set superseded_at = now()"
              " where superseded_at is null")
    c.execute("insert into verification.retention_policy (version, policy_hash) values (%s, %s)",
              (f"v1-{SUF}", f"hash-v1-{SUF}"))

def as_user(uid):
    """معاملة جديدة بهوية مضبوطة، كما تفعل الطبقة الوسيطة."""
    cur = svc.cursor()
    cur.execute("select set_config('app.user_id', %s, true)", (uid,))
    return cur


def as_app(uid):
    """ومعاملةٌ بدور التطبيق، لفحص أنه لا يملك منفذاً مباشراً."""
    cur = app.cursor()
    cur.execute("select set_config('app.user_id', %s, true)", (uid,))
    return cur

def store(cur, kind="national_id_front"):
    cur.execute("""select verification.store_verification_document(%s, %s, %s, %s, %s, %s, %s)""",
                (V_ID, kind, f"minio/{uuid.uuid4()}", f"ch-{uuid.uuid4().hex[:10]}",
                 psycopg2.Binary(b"wrapped"), "kms/key-1", 1024))
    return cur.fetchone()[0]

print("\n— الموافقة —")

cur = as_user(U_OWNER)
check("الرفع بلا موافقة يُرفض بصوت",
      raises(lambda: store(cur), "موافقة سارية"))
svc.rollback()

# موافقة على v1، ثم تُنسخ السياسة بـ v2 — الموافقة القديمة لا تكفي
with owner.cursor() as c:
    c.execute("insert into verification.consent (user_id, kind, policy_version) values (%s,'document_retention',%s)",
              (U_OWNER, f"v1-{SUF}"))
    c.execute("update verification.retention_policy set superseded_at = now() where version = %s", (f"v1-{SUF}",))
    c.execute("insert into verification.retention_policy (version, policy_hash) values (%s,%s)",
              (f"v2-{SUF}", f"hash-v2-{SUF}"))

cur = as_user(U_OWNER)
check("موافقة على نسخة سابقة لا تسمح بالرفع تحت النسخة السارية",
      raises(lambda: store(cur), "موافقة سارية"))
svc.rollback()

with owner.cursor() as c:
    c.execute("insert into verification.consent (user_id, kind, policy_version) values (%s,'document_retention',%s) returning id",
              (U_OWNER, f"v2-{SUF}"))
    CONSENT_V2 = c.fetchone()[0]

cur = as_user(U_OWNER)
DOC = store(cur)
svc.commit()
check("الرفع ينجح بموافقة على النسخة السارية", DOC is not None)

with owner.cursor() as c:
    c.execute("select consent_id from verification.verification_document where id = %s", (DOC,))
    check("المستند يحمل الموافقة التي جُمع تحتها", c.fetchone()[0] == CONSENT_V2)

print("\n— أثر القراءة —")

cur = as_user(U_OWNER)
check("القراءة بإذن غير موجود تُرفض",
      raises(lambda: cur.execute("select * from verification.read_verification_document(%s,%s)",
                                 (DOC, str(uuid.uuid4())))))
svc.rollback()

# الإذن والقراءة في نفس المعاملة: يجب أن يُرفض، وإلا رجع الأثر مع rollback
cur = as_user(U_OWNER)
cur.execute("select verification.authorize_document_read(%s)", (DOC,))
g_same = cur.fetchone()[0]
check("إذن أُنشئ في نفس المعاملة لا يُستخدم",
      raises(lambda: cur.execute("select * from verification.read_verification_document(%s,%s)", (DOC, g_same)),
             "هذه المعاملة"))
svc.rollback()

# المسار الصحيح: إذن يُودَع، ثم قراءة في معاملة تالية
cur = as_user(U_OWNER)
cur.execute("select verification.authorize_document_read(%s)", (DOC,))
GRANT = cur.fetchone()[0]
svc.commit()

with owner.cursor() as c:
    c.execute("select count(*) from event where type='document.read_authorized' and payload->>'document_id' = %s", (DOC,))
    check("حدث الإذن مُودَع قبل أي تسليم", c.fetchone()[0] == 1)

cur = as_user(U_OWNER)
cur.execute("select storage_path, wrapped_key from verification.read_verification_document(%s,%s)", (DOC, GRANT))
row = cur.fetchone()
check("القراءة بإذن مُودَع تُسلِّم المسار والمفتاح", row is not None and row[0].startswith("minio/"))
svc.rollback()   # ← rollback بعد القراءة

with owner.cursor() as c:
    c.execute("select count(*) from event where type='document.read_authorized' and payload->>'document_id' = %s", (DOC,))
    check("الأثر باقٍ بعد rollback معاملة القراءة", c.fetchone()[0] == 1)

cur = as_user(U_OWNER)
cur.execute("select verification.authorize_document_read(%s)", (DOC,))
G2 = cur.fetchone()[0]
svc.commit()
cur = as_user(U_OWNER)
cur.execute("select id from verification.read_verification_document(%s,%s)", (DOC, G2))
cur.fetchone()
svc.commit()
cur = as_user(U_OWNER)
check("الإذن لا يُستخدم مرتين",
      raises(lambda: cur.execute("select * from verification.read_verification_document(%s,%s)", (DOC, G2)), "استُهلك"))
svc.rollback()

print("\n— الصلاحية —")

cur = as_user(U_OTHER)
check("حساب آخر لا يُصدر إذناً على مستند غيره",
      raises(lambda: cur.execute("select verification.authorize_document_read(%s)", (DOC,)), "لا صلاحية"))
svc.rollback()

# ═══ الإدارةُ ليست المراجعة (MELK-0002 · `0009` · `0010`) ═══
# كان هنا «الإدارة تقرأ المستند» — وهو ما كانت `authorize_document_read` تسمح به
# بحراستها بـ`app_is_admin()`. و`0009` أعلن أن `app_is_reviewer()` «تحلّ محلّها في
# كل ما يخصّ المستندات»، **ولم يقع الاستبدالُ في هذه الدالّة حتى `0010`**.
# وأثرُ بقائه: `is_reviewer` عليه فهرسٌ فريدٌ يمنع أكثرَ من واحد، و`is_admin` بلا
# قيد — فكان كلُّ إداريٍّ يأذن لنفسه ببطاقةِ أيِّ مستخدمٍ وصورةِ وجهه.
cur = as_user(U_ADMIN)
check("والإدارةُ وحدَها لا تُصدر إذناً على مستند غيرها",
      raises(lambda: cur.execute("select verification.authorize_document_read(%s)", (DOC,)),
             "لا صلاحية"))
svc.rollback()

cur = as_user(U_REVIEWER)
cur.execute("select verification.authorize_document_read(%s)", (DOC,))
GA = cur.fetchone()[0]
svc.commit()
cur = as_user(U_REVIEWER)
cur.execute("select id from verification.read_verification_document(%s,%s)", (DOC, GA))
check("والمراجِعُ الواحدُ المسمّى يقرؤه", cur.fetchone() is not None)
svc.commit()
with owner.cursor() as c:
    c.execute("""select payload->>'as_admin' from event
                 where type='document.read_authorized' and actor_id = %s
                 order by occurred_at desc limit 1""", (U_REVIEWER,))
    check("والحدثُ يميّز القراءةَ بصفةٍ لا بملكية", c.fetchone()[0] == "true")

print("\n— السحب —")

cur = as_user(U_OWNER)
cur.execute("select verification.withdraw_consent(%s, 'اختبار')", (CONSENT_V2,))
cur.fetchone()
svc.commit()

cur = as_user(U_OWNER)
check("بعد السحب لا رفع جديد",
      raises(lambda: store(cur, "ownership_proof"), "موافقة سارية"))
svc.rollback()

with owner.cursor() as c:
    c.execute("select count(*) from verification.verification_document where id = %s", (DOC,))
    check("السحب لا يحذف مستنداً قائماً (ADR-0007)", c.fetchone()[0] == 1)
    c.execute("select count(*) from verification.consent where id = %s", (CONSENT_V2,))
    check("السحب لا يحذف الموافقة الأصلية", c.fetchone()[0] == 1)

cur = as_user(U_OWNER)
cur.execute("select verification.authorize_document_read(%s)", (DOC,))
G3 = cur.fetchone()[0]
svc.commit()
cur = as_user(U_OWNER)
cur.execute("select id from verification.read_verification_document(%s,%s)", (DOC, G3))
check("المستند القائم يبقى مقروءاً بأثره بعد السحب", cur.fetchone() is not None)
svc.commit()

print("\n— إنفاذ الحدّ —")

cur = as_app(U_OWNER)
check("لا قراءة مباشرة لدور التطبيق على verification_document",
      raises(lambda: cur.execute("select * from verification.verification_document limit 1"), sqlstate=DENIED))
app.rollback()

cur = as_app(U_OWNER)
check("لا حذف على verification_document",
      raises(lambda: cur.execute("delete from verification.verification_document where id = %s", (DOC,)), sqlstate=DENIED))
app.rollback()

cur = as_app(U_OWNER)
check("لا قراءة مباشرة على document_read_grant",
      raises(lambda: cur.execute("select * from verification.document_read_grant limit 1"), sqlstate=DENIED))
app.rollback()

# **وصار لا يملك النداءَ كذلك.** قبل تذكرة 04 كان مسارُ المستندات مغلقاً على
# الجداول مفتوحاً على الدوالّ لدور التطبيق. وبعد النقل صار الحدُّ لدور
# `verification` وحده — و`0006` الفرع (س) يرصد عودةَ المنح: «نقلُ دالةٍ إلى
# مخططها نقلٌ للحدّ نفسه».
cur = as_app(U_OWNER)
check("ولا نداءَ لدور التطبيق على authorize_document_read",
      raises(lambda: cur.execute("select verification.authorize_document_read(%s)", (DOC,)),
             sqlstate=DENIED))
app.rollback()

cur = as_app(U_OWNER)
check("ولا على store_verification_document",
      raises(lambda: cur.execute(
          "select verification.store_verification_document(%s,%s,%s,%s,%s,%s,%s)",
          (V_ID, "national_id_front", "minio/x", "ch-x",
           psycopg2.Binary(b"w"), "kms/key-1", 1)), sqlstate=DENIED))
app.rollback()

print("\n— مسارُ الرفع: الموافقةُ ثم سجلُّ تحقّقِ الهوية —")
# **يُنادى لا يُقرأ نصُّه**: `test_owner_upload` يفحص أن الدالّتين في الكود، و
# PL/pgSQL لا يفحص قيمَ الأنواع عند الإنشاء — فكان `level = 'identity'` يسقط
# عند أول رفعٍ حقيقيّ ولا يُمسكه شيء (verification/0011).
cur = as_user(U_OTHER)
cur.execute("select verification.grant_document_retention_consent()")
consent_a = cur.fetchone()[0]
cur.execute("select verification.grant_document_retention_consent()")
check("منحُ الموافقة صالحٌ لإعادة النداء: نفسُ المعرّف",
      cur.fetchone()[0] == consent_a)
cur.execute("select verification.open_identity_verification(%s)", (f"hash-id-{SUF}",))
ver_a = cur.fetchone()[0]
check("سجلُّ تحقّقِ الهوية يُفتح بمستوى «هوية»", ver_a is not None)
cur.execute("select verification.open_identity_verification(%s)", (f"hash-id2-{SUF}",))
check("وثاني مستندٍ يعود إلى السجلِّ المعلَّق نفسه", cur.fetchone()[0] == ver_a)
svc.commit()

cur = as_app(U_OWNER)
cur.execute("select problem from rls_enforcement_problems()")
problems = [r[0] for r in cur.fetchall()]
check("الحدّ نافذ: صفر خلل", len(problems) == 0, problems)
app.rollback()

print(f"\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
