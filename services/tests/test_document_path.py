"""مسارُ المستند: السردُ وصفٌ، والمحتوى بإذنٍ لمرةٍ واحدةٍ وسجلٍّ.

المرجع: تذكرة #240 · `db/verification/migrations/0008_reviewer_document_index.sql`
· MELK-0002.

**وما يُفحص هنا حدُّ الوصول لا التخزين.** مخزنُ التطوير نصٌّ صريحٌ في مجلدٍ
مُستبعَدٍ من git، ولا يُدَّعى فيه تعمية (`services/_shared/dev_document_store.py`).
والحدُّ الذي يبقى صحيحاً حين يحلّ المخزنُ الحقيقيُّ محلَّه هو هذا: **لا تُسلَّم
ورقةٌ إلا بإذنٍ أُنشئ في معاملةٍ سابقة واستُهلك، وكلُّ قراءةٍ تُكتب**.

يحتاج Postgres نافذاً بعد `db/apply.sh`، وبيانات `db/fixtures/seed_documents.py`.
"""
import os
import sys
import uuid
from pathlib import Path

import psycopg2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

ok = fail = skip = 0


def check(name, cond, extra=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {name}")
    else:
        fail += 1
        print(f"  FAIL  {name} {extra}")


def _c(user, pw):
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user, password=pw,
        dbname=os.environ.get("DB_NAME", "akar"),
    )


owner = _c("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
owner.autocommit = True
svc = _c("akar_verification", os.environ.get("SERVICE_DB_PASSWORD", ""))


def q(sql, args=None, conn=None):
    with (conn or owner).cursor() as c:
        c.execute(sql, args)
        return c.fetchall()


# ═══════════ ١ · السردُ وصفٌ لا مسار ═══════════
#
# **لو حمل `storage_path` سقط الحدُّ كلُّه**: من عرف المسارَ لم يحتج إذناً.
cols = [
    r[0]
    for r in q(
        """select p.parameter_name
           from information_schema.parameters p
           join information_schema.routines r
             on r.specific_name = p.specific_name
           where r.routine_schema = 'verification'
             and r.routine_name = 'documents_for_lister'
             and p.parameter_mode = 'OUT'"""
    )
]
check("سردُ المستندات لا يُرجع مسارَ تخزين", "storage_path" not in cols, cols)
check("ولا يُرجع المفتاحَ المُغلَّف", "wrapped_key" not in cols, cols)
check("ولا بصمةَ المحتوى", "content_hash" not in cols, cols)

# ═══════════ ٢ · ولا يُسرَد لغير المراجِع ═══════════
rows = q("select user_id, id from verification.verification_document limit 1")
if not rows:
    print("  SKIP  لا مستندَ في القاعدة — شغّل db/fixtures/seed_documents.py")
    skip += 1
else:
    lister, doc_id = rows[0]
    reviewer = q("select id from identity.app_user where is_reviewer limit 1")
    non_reviewer = q(
        "select id from identity.app_user where not is_reviewer limit 1"
    )

    def as_identity(user_id, sql, args=None):
        with svc.cursor() as c:
            c.execute("select set_config('app.user_id', %s, true)", (str(user_id),))
            c.execute(sql, args)
            out = c.fetchall()
        svc.rollback()
        return out

    if non_reviewer:
        got = as_identity(
            non_reviewer[0][0],
            "select * from verification.documents_for_lister(%s)",
            (str(lister),),
        )
        check("غيرُ المراجِع لا يُسرَد له شيء", got == [], got)
    if reviewer:
        got = as_identity(
            reviewer[0][0],
            "select * from verification.documents_for_lister(%s)",
            (str(lister),),
        )
        check("والمراجِعُ يُسرَد له", len(got) > 0)

    # ═══════════ ٣ · والمحتوى لا يُسلَّم بلا إذن ═══════════
    bogus = str(uuid.uuid4())
    try:
        with svc.cursor() as c:
            c.execute("select set_config('app.user_id', %s, true)",
                      (str(reviewer[0][0]) if reviewer else str(lister),))
            c.execute(
                "select * from verification.read_verification_document(%s, %s)",
                (str(doc_id), bogus),
            )
            got = c.fetchall()
        svc.rollback()
        check("إذنٌ مُختلَقٌ لا يُسلِّم شيئاً", not got, got)
    except psycopg2.Error as e:
        svc.rollback()
        check("إذنٌ مُختلَقٌ يُرفض بصوت", True, str(e)[:60])

    # ═══════════ ٤ · وكلُّ فتحٍ يُكتب في السجلّ ═══════════
    before = q(
        "select count(*) from event where type = 'document.read_authorized'"
    )[0][0]
    if reviewer:
        with svc.cursor() as c:
            c.execute("select set_config('app.user_id', %s, true)",
                      (str(reviewer[0][0]),))
            c.execute("select verification.authorize_document_read(%s)",
                      (str(doc_id),))
            grant = c.fetchone()[0]
        svc.commit()
        after = q(
            "select count(*) from event where type = 'document.read_authorized'"
        )[0][0]
        check("الإذنُ يكتب في سجلِّ الوصول", after == before + 1,
              f"{before} → {after}")

        # **والإذنُ لمرةٍ واحدة**: استهلاكُه مرتين يسقط.
        def consume():
            with svc.cursor() as c:
                c.execute("select set_config('app.user_id', %s, true)",
                          (str(reviewer[0][0]),))
                c.execute(
                    "select storage_path from"
                    " verification.read_verification_document(%s, %s)",
                    (str(doc_id), str(grant)),
                )
                out = c.fetchall()
            svc.commit()
            return out

        try:
            first = consume()
            check("الإذنُ يُسلِّم مرةً", len(first) == 1, first)
        except psycopg2.Error as e:
            svc.rollback()
            check("الإذنُ يُسلِّم مرةً", False, str(e)[:80])
            first = []
        try:
            second = consume()
            check("ولا يُسلِّم مرتين", not second, second)
        except psycopg2.Error as e:
            svc.rollback()
            check("ولا يُسلِّم مرتين — يُرفض بصوت", True, str(e)[:60])

        # ═══════════ ٥ · والبايتاتُ تُطابق بصمتَها ═══════════
        if first:
            sys.path.insert(0, str(ROOT / "services"))
            from _shared import dev_document_store

            path = first[0][0]
            if str(path).startswith("dev://"):
                import hashlib

                want = q(
                    "select content_hash from verification.verification_document"
                    " where id = %s",
                    (str(doc_id),),
                )[0][0]
                got_hash = hashlib.sha256(dev_document_store.get(path)).hexdigest()
                check("بايتاتُ المخزن تُطابق بصمةَ الصفّ", got_hash == want)

print(f"\n{ok} PASS · {fail} FAIL · {skip} SKIP")
sys.exit(1 if fail else 0)
