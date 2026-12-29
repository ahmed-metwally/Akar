# -*- coding: utf-8 -*-
"""#68 · MELK-0005 — أدلةُ الملكية: الورقةُ تُعرَف، والقبولُ يُسمَع.

**وما يُفحص هنا ليس «المستنداتُ ستة» عدّاً**: هو أن المراجِعَ يعرف أيَّ ورقةٍ بين
يديه. و«تُقبل سواءً بلا سلّم» يمنع أن تُرتَّب درجاتٍ أو أولويةَ طابور، ولا يقول
إنها شيءٌ واحد — **وتقديرٌ بلا معرفةِ الورقة ليس تقديراً**.
"""
import os
import sys

import psycopg2

ok = fail = 0


def check(label, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
        print(f"  PASS  {label}")
    else:
        fail += 1
        print(f"  FAIL  {label} {detail}")


conn = psycopg2.connect(
    host=os.environ.get("DB_HOST", "127.0.0.1"),
    port=os.environ.get("DB_PORT", "5432"),
    dbname=os.environ.get("DB_NAME", "akar"),
    user="postgres",
    password=os.environ["POSTGRES_PASSWORD"],
)
conn.autocommit = True


def rows(sql, *args):
    with conn.cursor() as c:
        c.execute(sql, args or None)
        return c.fetchall()


print("=== 1. صحةُ النفاذ وصحةُ التوقيع ورقتان لا ورقة ===")

kinds = [r[0] for r in rows(
    "select enumlabel from pg_enum e join pg_type t on t.oid = e.enumtypid"
    " join pg_namespace n on n.oid = t.typnamespace"
    " where n.nspname = 'verification' and t.typname = 'primary_doc_kind'"
    " order by e.enumsortorder")]

# **والفرقُ بينهما ليس تسميةً**: «صحة ونفاذ» حكمٌ قضائيٌّ بصحة العقد ونفاذه،
# و«صحة توقيع» تصديقٌ على التوقيع وحدَه — لا يُثبت الملكيةَ ولا صحةَ العقد.
# فمراجِعٌ يرى قيمةً واحدةً لهما لا يعرف أيَّهما قُدِّم إليه.
check("ثَمَّ قيمةٌ لصحة النفاذ وأخرى لصحة التوقيع",
      "validity_judgment" in kinds and "signature_authentication" in kinds,
      " · ".join(kinds))
check("والمستنداتُ ستٌّ لا خمس", len(kinds) == 6, f"={len(kinds)}")

print("\n=== 2. ولكلِّ ورقةٍ تسميةٌ تخصُّها ===")

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "verification.config.settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "test-only")
import django  # noqa: E402

django.setup()
from verification.api import review  # noqa: E402

labels = review.DOC_LABEL
check("تسميةٌ لكلِّ قيمةٍ من الستّ",
      set(labels) == set(kinds), str(set(kinds) - set(labels)))
check("ولا تسميتان متطابقتان",
      len(set(labels.values())) == len(labels))
# **و«أو» في تسميةٍ هي علامةُ الدمج**: قيمةٌ تُغطّي ورقتين تُخفي عن المراجِع
# أيَّهما بين يديه — وهكذا وُجد هذا العطبُ أصلاً.
joined = [k for k, v in labels.items() if " أو " in v]
check("ولا تسميةَ تجمع ورقتين بـ«أو»", not joined, str(joined))

print("\n=== 3. والطابورُ أقدمُ تقديمٍ أولاً، لا نوعُ ورقةٍ أولاً ===")

# **وهذا ما يحرس «تُقبل سواءً بلا سلّم»** (MELK-0005): إضافةُ قيمةٍ سادسةٍ
# مباحة، **وترتيبُ الطابور بنوع الورقة ممنوع**. فلو تسرّب السلّمُ يوماً فمن باب
# الترتيب يتسرّب، لا من باب القيم.
import uuid  # noqa: E402

suffix = uuid.uuid4().hex[:8]
with conn.cursor() as c:
    c.execute("select set_config('app.service','auth',false)")
    # **والاسمُ أربعةُ أعمدة منذ #190**: `display_name` مولَّدٌ، فإدراجُه يسقط.
    c.execute("insert into identity.app_user (phone, given_name, father_name,"
              " grandfather_name, family_name)"
              " values (%s,'أ','ب','ج','د') returning id",
              (f"+2010{suffix[:7]}",))
    lister = c.fetchone()[0]
    # **ويُقدَّم الأضعفُ سنداً أولاً بقصد**: لو رُتِّب الطابورُ بالقوة لتقدّم
    # السندُ المسجّلُ عليه — فالترتيبُ الزمنيُّ هو ما يُفحص لا العكس.
    order = ["signature_authentication", "unregistered_contract",
             "registered_deed", "validity_judgment"]
    ids = []
    for i, kind in enumerate(order):
        c.execute(
            "insert into verification.ownership_evidence"
            " (lister_id, property_id, primary_doc_kind, status, submitted_at)"
            " values (%s,%s,%s,'pending', now() + make_interval(secs => %s))"
            " returning id",
            (lister, str(uuid.uuid4()), kind, i))
        ids.append(c.fetchone()[0])

# **والطابورُ يُقرأ بعينِ مراجِع**: سياسةُ `evidence_read` تقصره على صاحب
# الصفِّ أو مراجِعٍ (`app_is_reviewer()`)، فقراءةٌ بلا هويّةٍ تُرجع فارغاً —
# وحالةٌ تفحص الترتيبَ على قائمةٍ فارغةٍ تمرُّ بلا أن تفحص شيئاً.
with conn.cursor() as c:
    c.execute("select set_config('app.service','auth',false)")
    # **والمراجِعُ واحدٌ في المنظومة كلِّها**: `app_user_one_reviewer_idx` فهرسٌ
    # فريدٌ على `(true) where is_reviewer` — وهو قيدٌ مقصود (MELK-0006: طاقةُ
    # المراجعة معلومةٌ لا مفتوحة). فيُستعمل القائمُ ولا يُنشأ ثانٍ.
    c.execute("select id from identity.app_user where is_reviewer limit 1")
    found = c.fetchone()
    if found:
        reviewer = found[0]
    else:
        c.execute("insert into identity.app_user (phone, given_name, father_name,"
                  " grandfather_name, family_name, is_reviewer)"
                  " values (%s,'مراجِع','ب','ج','د',true) returning id",
                  (f"+2011{suffix[:7]}",))
        reviewer = c.fetchone()[0]

from django.db import connections  # noqa: E402

with connections["default"].cursor() as dc:
    dc.execute("select set_config('app.user_id', %s, false)", [str(reviewer)])
    dc.execute("select set_config('app.service', 'verification', false)")

q = review.queue(page=1, size=50)
got = [str(it["evidence_id"]) for it in q["items"] if str(it["evidence_id"]) in {str(i) for i in ids}]
check("الترتيبُ ترتيبُ التقديم لا ترتيبُ قوّةِ السند",
      got == [str(i) for i in ids], str(got))
# **والموضعُ يُقاس بين صفوفي لا في الطابور كلِّه**: ملفاتٌ أخرى تُقدّم أدلّةً
# أقدمَ، فحالةٌ تقول «أولُ الطابور» تحمرُّ على ترتيبِ تشغيل الملفات لا على سلوك.
positions = {str(it["evidence_id"]): i for i, it in enumerate(q["items"])}
check("والسندُ المسجّلُ خلفَ تصديقِ التوقيع — فلا تقدُّمَ بالقوة",
      positions[str(ids[2])] > positions[str(ids[0])],
      f"مسجّل={positions.get(str(ids[2]))} توقيع={positions.get(str(ids[0]))}")

print("\n=== 4. والقبولُ يُنشر — فالعقدُ كان بلا ناشر ===")

# `contracts/events/EvidenceApproved.{md,json}` مودَعان منذ #193، وتعليقُ العقد
# يقول «عيّنةٌ مودعة **يستعملها الناشرُ والمستهلكُ معاً**». و`decide_evidence`
# كانت تكتب `evidence_event` المحليَّ وحدَه — **فلا أحدَ خارج `verification`
# يعلم بالقبول**، والمستهلكُ ينتظر حدثاً لا يأتي.
import json  # noqa: E402
import pathlib  # noqa: E402

sample_path = (pathlib.Path(__file__).resolve().parents[2]
               / "contracts" / "events" / "EvidenceApproved.json")
sample = json.loads(sample_path.read_text(encoding="utf-8"))[0]["event"]
business = {k for k in sample if k not in ("event_id", "schema_version")}


def decide(evidence_id, decision, rule="قاعدةُ المراجِع", rejection=None):
    with conn.cursor() as c:
        c.execute("select set_config('app.user_id', %s, false)", (str(reviewer),))
        c.execute("select set_config('app.service','verification',false)")
        c.execute("select verification.decide_evidence(%s,%s,%s,%s)",
                  (evidence_id, decision, rule, rejection))


def outbox_for(evidence_id):
    with conn.cursor() as c:
        c.execute("select contract, schema_version, payload from verification.outbox"
                  " where payload->>'property_id' = ("
                  "   select property_id::text from verification.ownership_evidence"
                  "    where id = %s)", (evidence_id,))
        return c.fetchall()


decide(ids[0], "approve")
published = outbox_for(ids[0])
check("القبولُ يكتب حدثاً في صندوق verification الصادر", len(published) == 1,
      f"={len(published)}")
if published:
    contract, version, payload = published[0]
    check("  والعقدُ EvidenceApproved", contract == "EvidenceApproved", contract)
    check("  ونسخةُ المخطط ١", version == 1, f"={version}")
    # **والحقولُ حقولُ العيّنة المودَعة لا ما يختاره الناشر**: عيّنةٌ يستعملها
    # الطرفان ثم ناشرٌ يُرسل غيرَها تعني مستهلكاً يقرأ مفتاحاً غيرَ موجود.
    check("  وحقولُه حقولُ العيّنة المودَعة بعينها",
          set(payload) == business, f"{sorted(payload)} ≠ {sorted(business)}")
    check("  والمُعلِنُ والعقارُ والمراجِعُ هم هؤلاء",
          payload.get("lister_id") == str(lister)
          and payload.get("reviewer_id") == str(reviewer),
          str(payload))

# **والرفضُ والتصعيدُ لا يُنشران**: العقدُ اسمُه `EvidenceApproved`، وحدثٌ
# يُنشر على الرفض يجعل مستهلكاً يفتح ما رُفض.
decide(ids[1], "reject", rejection="صورةُ السند غيرُ واضحة")
check("والرفضُ لا يُنشر شيئاً", len(outbox_for(ids[1])) == 0)
decide(ids[2], "escalate")
check("والتصعيدُ كذلك", len(outbox_for(ids[2])) == 0)

print("\n=== 5. وقاعدةُ الحكم إلزاميةٌ على القرار لا اختيارية ===")

# **وهي ليست حقلَ ملاحظات** (`SYSTEM.md` §1): هي المادةُ التي تتحوّل بعد نحو
# خمسين إعلاناً إلى مصفوفة الأدلة، فمحرّكُ الأتمتة يُبنى عليها. وقرارٌ بلا
# قاعدةٍ مكتوبةٍ يعني مراجِعاً يحكم بما لا يُستخرج منه قاعدة.
with conn.cursor() as c:
    c.execute(
        "insert into verification.ownership_evidence"
        " (lister_id, property_id, primary_doc_kind, status)"
        " values (%s,%s,'registered_deed','pending') returning id",
        (lister, str(uuid.uuid4())))
    blank_case = c.fetchone()[0]

blank_err = None
try:
    decide(blank_case, "approve", rule="   ")
except psycopg2.Error as e:
    conn.rollback()
    blank_err = e
check("قبولٌ بقاعدةٍ فارغةٍ مرفوض", blank_err is not None)
check("  والرسالةُ تقول للمراجِع ما يلزمه، لا نصَّ قيدٍ لا يُقرأ",
      blank_err is not None and "إلزامية" in str(blank_err),
      str(blank_err)[:120])

# **وتحت الرسالةِ قيدٌ في القاعدة، لا الرسالةُ وحدَها.** الدالّةُ بابٌ، وتعديلٌ
# مباشرٌ يتجاوزها — من نصٍّ تشغيليٍّ أو هجرةٍ قادمة — يجب أن يُرَدّ كذلك. وإلا
# كان الشرطُ نيّةً في طبقةِ خدمةٍ لا حدّاً.
direct_err = None
conn.autocommit = False
with conn.cursor() as c:
    try:
        c.execute(
            "update verification.ownership_evidence"
            " set status='approved', reviewed_by=%s, reviewed_at=now(),"
            "     reviewer_rule_note=null where id=%s",
            (reviewer, blank_case))
    except psycopg2.Error as e:
        direct_err = e
    finally:
        conn.rollback()
        conn.autocommit = True
check("  وتعديلٌ مباشرٌ يتجاوز الدالّةَ يَرُدُّه القيد",
      direct_err is not None
      and "evidence_decision_states_rule" in str(direct_err),
      str(direct_err)[:120])
check("  ولم يتغيّر شيء",
      rows("select status from verification.ownership_evidence where id=%s",
           blank_case)[0][0] == "pending")

# **والمعلَّقُ يُعفى بقصد**: الدليلُ يُقدَّم قبل أن ينظر فيه أحد، فاشتراطُ قاعدةٍ
# على `pending` يمنع التقديمَ نفسَه.
check("والتقديمُ المعلَّقُ لا يلزمه قاعدة",
      rows("select count(*) from verification.ownership_evidence"
           " where status='pending' and reviewer_rule_note is null")[0][0] > 0)

print("\n=== 6. ولا شارةَ توثيقٍ ولا مستوى في أيِّ مخرَج (MELK-0019) ===")

# **وحتى في مخرَج المراجِع**: `_view` هو ما يُعرض في اللوحة، ومفتاحٌ اسمُه
# «مستوى» أو «درجة» أو «شارة» فيه يصير عموداً في الشاشة ثم حقلاً في الواجهة.
view_keys = set(q["items"][0]) if q["items"] else set()
banned = [k for k in view_keys
          if any(w in k for w in ("level", "tier", "badge", "score", "verified_"))]
check("لا مفتاحَ مستوىً أو شارةٍ في مخرَج المراجِع", not banned, str(banned))
# ولا في قيم التسميات: شارةٌ تُكتب نصّاً تُقرأ شارة.
label_text = " ".join(review.DOC_LABEL.values()) + " " + " ".join(
    review.STATUS_LABEL.values())
check("ولا في التسمياتِ نفسِها",
      not any(w in label_text for w in ("موثَّق", "موثق", "شارة", "درجة")),
      label_text)

print("\n=== 7. وحارسُ الهجرة يَرُدُّ صفّاً بالمعنى المدموج ===")

# **وبغير هذه الحالة يبقى الحارسُ بلا فحص**: الجدولُ فارغٌ في قاعدتي، فالحارسُ
# يمرُّ دائماً — وإسقاطُه لا يُحمِّر شيئاً. فتُعاد الهجرةُ على صفٍّ يحمل القيمةَ
# القديمة، ويُشترط أن تَرُدّ.
#
# **والقيمةُ تُقرأ بمعناها الجديد بعد الهجرة** («صحةُ ونفاذٍ» وحدَها)، فصفٌّ
# كُتب قبلها لا يُعرف أيَّ الورقتين كان — والاختيارُ عنه تخمينٌ على دليلِ ملكية.
migration_sql = (pathlib.Path(__file__).resolve().parents[2] / "db"
                 / "verification" / "migrations"
                 / "0009_signature_authentication.sql").read_text(encoding="utf-8")

conn.autocommit = False
guard_err = None
with conn.cursor() as c:
    try:
        c.execute(
            "insert into verification.ownership_evidence"
            " (lister_id, property_id, primary_doc_kind, status)"
            " values (%s,%s,'validity_judgment','pending')",
            (lister, str(uuid.uuid4())))
        # `begin`/`commit` في نصِّ الهجرة لا يُمرَّران: المعاملةُ قائمةٌ هنا.
        c.execute(migration_sql.replace("begin;", "").replace("commit;", ""))
    except psycopg2.Error as e:
        guard_err = e
    finally:
        conn.rollback()
        conn.autocommit = True

check("إعادةُ الهجرة على صفٍّ بالمعنى المدموج تُرَدّ", guard_err is not None)
check("  والرسالةُ تقول ما يُفعل: تُراجَع الأوراقُ بالعين ويُعاد وسمُها",
      guard_err is not None and "يُعاد وسمُها" in str(guard_err),
      str(guard_err)[:140])
check("  ولا تُخمِّن الهجرةُ أيَّ الورقتين كان",
      guard_err is not None and "تخمينٌ" in str(guard_err),
      str(guard_err)[:140])

print(f"\n{'='*48}\nنجح {ok} · فشل {fail}")
sys.exit(1 if fail else 0)
