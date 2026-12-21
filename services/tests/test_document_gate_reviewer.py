"""بوّابةُ المستند تسأل عن المراجِع لا عن الإدارة — #162.

**العطبُ الذي تمسكه هذه الحالات**: `0008_named_reviewer` فصل الصلاحيتين،
ونقل طابورَ المراجعة وقرارَه إلى `app_is_reviewer()`. **والمستنداتُ لم تنتقل**:
`authorize_document_read` في `0005_document_retention` بقي يسأل
`app_is_admin()`. فكلُّ إداريٍّ ما زال يفتح بطاقةَ أيِّ مصريٍّ وسندَ ملكيته —
وهو بعينه التعرُّضُ الذي كُتب `0008` ليُغلقه، وقد بقي مفتوحاً في الموضع الذي
فيه المستندات، لا في الطابور.

**ولا تُنقل المواضعُ الأربعة كلُّها**، خلافاً لما قالته التذكرةُ أول ما فُتحت:
موضعان منها على `consent` و`consent_withdrawal`، والموافقةُ سجلٌّ امتثالٍ لا
مستندَ تحقُّق — فتبقى للإدارة. والمنقولُ موضعٌ واحد: بوّابةُ المستند.
"""

import os
import uuid

import psycopg2

ok = fail = 0


def conn(user, password):
    c = psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=user,
        password=password,
    )
    return c


def check(label, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {label}")
    else:
        fail += 1
        print(f"  FAIL  {label}" + (f" — {detail}" if detail else ""))


mig = conn("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
mig.autocommit = True
app = conn(os.environ["APP_DB_USER"], os.environ["APP_DB_PASSWORD"])

U_OWNER = str(uuid.uuid4())
U_ADMIN = str(uuid.uuid4())
U_REV = str(uuid.uuid4())
V_ID = str(uuid.uuid4())
SUF = uuid.uuid4().hex[:8]

with mig.cursor() as c:
    # **مراجِعٌ واحدٌ في القاعدة كلِّها** بفهرسٍ جزئيٍّ فريد (0008_named_reviewer)،
    # فيُنزَع الوسمُ عمّن يحمله قبل وسمِ مراجِعِ هذه الحالة. والطقمُ يُعيده؟ لا —
    # القاعدةُ تُبنى نظيفةً لكل جولة، والترتيبُ بين الملفات لا يُعوَّل عليه.
    c.execute("update app_user set is_reviewer = false where is_reviewer")
    c.execute(
        """insert into app_user (id, phone, display_name, is_admin, is_reviewer) values
             (%s, %s, 'مالك',   false, false),
             (%s, %s, 'إدارة',  true,  false),
             (%s, %s, 'مراجِع', false, true)""",
        (U_OWNER, f"+2011{SUF}1", U_ADMIN, f"+2011{SUF}2", U_REV, f"+2011{SUF}3"),
    )
    c.execute(
        "insert into verification (id, user_id, level, document_hash) values (%s,%s,'utility_bill',%s)",
        (V_ID, U_OWNER, f"h-{SUF}"),
    )
    # سياسةٌ سارية: الفهرسُ يسمح بواحدةٍ في القاعدة كلِّها، فتُنسخ القائمةُ إن وُجدت.
    c.execute("update retention_policy set superseded_at = now() where superseded_at is null")
    c.execute(
        "insert into retention_policy (version, policy_hash) values (%s,%s)",
        (f"gate-{SUF}", f"hash-{SUF}"),
    )
    c.execute(
        "insert into consent (user_id, kind, policy_version) values (%s,'document_retention',%s)",
        (U_OWNER, f"gate-{SUF}"),
    )

with app.cursor() as c:
    c.execute("select set_config('app.user_id', %s, true)", (U_OWNER,))
    c.execute(
        "select store_verification_document(%s,%s,%s,%s,%s,%s,%s)",
        (V_ID, "national_id_front", f"minio/{uuid.uuid4()}", f"ch-{SUF}",
         psycopg2.Binary(b"wrapped"), "kms/key-1", 1024),
    )
    DOC = c.fetchone()[0]
app.commit()


def authorize(uid):
    """الخطوةُ الأولى من البوّابة: مَن يُصدَر له إذن."""
    cur = app.cursor()
    try:
        cur.execute("select set_config('app.user_id', %s, true)", (uid,))
        cur.execute("select authorize_document_read(%s)", (DOC,))
        grant = cur.fetchone()[0]
        app.commit()
        return True, str(grant)
    except psycopg2.Error as e:
        app.rollback()
        return False, str(e).strip().splitlines()[0]


print("\n=== بوّابةُ المستند: مَن يُصدَر له إذن ===")

granted, msg = authorize(U_OWNER)
check("صاحبُ المستند يُؤذن له", granted, msg)

granted, msg = authorize(U_REV)
check("والمراجِعُ المسمّى يُؤذن له", granted, msg)

# **هذه هي الحالةُ التي تمسك العطب.**
granted, msg = authorize(U_ADMIN)
check("والإداريُّ الذي ليس مراجِعاً يُمنع", not granted, f"أُذن له: {msg}")

print("\n=== والسجلُّ لا يكذب على قارئه ===")

with mig.cursor() as c:
    c.execute(
        "select count(*) from information_schema.columns "
        "where table_name = 'document_read_grant' and column_name = 'as_admin'"
    )
    check("ولا عمودَ `as_admin` على الإذن", c.fetchone()[0] == 0)

    c.execute(
        "select count(*) from information_schema.columns "
        "where table_name = 'document_read_grant' and column_name = 'as_reviewer'"
    )
    check("بل `as_reviewer`", c.fetchone()[0] == 1)

    c.execute(
        "select count(*) from event where type = 'document.read_authorized' and payload ? 'as_admin'"
    )
    check("ولا مفتاحَ `as_admin` في حدثٍ واحد", c.fetchone()[0] == 0)

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
