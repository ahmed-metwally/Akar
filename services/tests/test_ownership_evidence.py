"""أدلّةُ الملكية: الكيانُ على زوج، وستةٌ تُقبل سواءً — #68 · MELK-0005.

**والدليلُ على وحدةٍ بعينها لا على المُعلِن**: مُعلِنٌ له وحدتان يحتاج دليلين.

**وستةُ مستنداتٍ تُقبل سواءً بلا سلّمٍ ولا أولويةِ طابور**: المراجِعُ يحكم بتقديره
بغير قائمة أدلةٍ ثابتة (MELK-0005). فلا عمودَ ترتيبٍ ولا وزنٍ ولا أفضليةَ نوع.

**وملكيةُ العداد شرطٌ عامٌّ مستقل** لا مقوٍّ لمستندٍ بعينه، وعدّادٌ واحدٌ يكفي،
و«غريب» هي ما تُحوِّل للمراجعة لا ما يُرفض آلياً — «اشترى من غريبٍ ولم ينقل
العداد» تضمّ تاجرَ العقارات وكتلةً كبيرةً من الملاك الصادقين معاً.

**و`reviewer_rule` ليس حقلَ ملاحظات**: هو المادةُ التي تصير مصفوفةَ الأدلة بعد
نحو خمسين إعلاناً، فجمعُه من أول إعلان (`SYSTEM.md` §1).
"""
import os
import psycopg2

CHECK_VIOLATION = "23514"
UNIQUE_VIOLATION = "23505"
FK_VIOLATION = "23503"
NOT_NULL = "23502"
RAISED = "P0001"

SIX_DOCUMENTS = (
    "registered_deed", "validity_judgment", "signature_judgment",
    "inheritance_deed", "customary_contract", "special_power_of_attorney",
)
RELATIONS = ("self", "father", "mother", "brother", "son", "principal", "stranger")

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


def attempt(sql, params=None):
    """يُرجع رمزَ الخطأ أو None عند النجاح."""
    try:
        with owner.cursor() as c:
            c.execute(sql, params)
        return None
    except psycopg2.Error as exc:
        owner.rollback()
        return exc.pgcode


LISTER = "68000000-0000-4000-8000-00000000000a"
OTHER = "68000000-0000-4000-8000-00000000000b"
REVIEWER = "68000000-0000-4000-8000-00000000000c"
MIGRATION_ACTOR = "00000000-0000-4000-8000-000000000000"

with owner.cursor() as c:
    c.execute(
        """insert into identity.app_user (id, phone, display_name, is_admin) values
             (%s, '+201000000681', 'مُعلِنٌ له وحدتان', false),
             (%s, '+201000000682', 'مُعلِنٌ آخر', false),
             (%s, '+201000000683', 'المراجِعُ المسمّى', true)
           on conflict (id) do nothing""", (LISTER, OTHER, REVIEWER))
    c.execute("select set_config('app.user_id', %s, false)", (MIGRATION_ACTOR,))
    c.execute(
        """insert into verification.setting (key, value, updated_by)
           values ('reviewer_user_id', %s, %s)
           on conflict (key) do update set value = excluded.value""",
        (REVIEWER, MIGRATION_ACTOR))
    c.execute(
        """insert into catalog.markaz (name, sort_order) values ('الزقازيق', 1)
           on conflict (name) do nothing""")
    props = []
    for i in range(3):
        c.execute(
            """insert into catalog.property
                   (owner_id, type, markaz, area_size, area_unit, location)
               values (%s, %s, 'الزقازيق', 120, 'sqm',
                       st_setsrid(st_makepoint(31.5, 30.58), 4326)::geography)
               returning id""",
            (LISTER, "land" if i == 2 else "apartment"))
        props.append(c.fetchone()[0])
P1, P2, LAND = props


print("\n=== 1. الكيانُ على زوج (مُعلِن، عقار) ===")

check("جدولُ ownership_evidence في verification",
      val("""select count(*) from pg_class c join pg_namespace n on n.oid = c.relnamespace
             where n.nspname = 'verification' and c.relname = 'ownership_evidence'""") == 1)


def add(lister, prop, kind="registered_deed", **kw):
    cols = dict(meter_kind="electricity", meter_holder_name="نفسُ المُعلِن",
                meter_relation="self")
    cols.update(kw)
    names = ", ".join(["lister_id", "property_id", "document_kind"] + list(cols))
    marks = ", ".join(["%s"] * (3 + len(cols)))
    return attempt(
        f"insert into verification.ownership_evidence ({names}) values ({marks})",
        [lister, prop, kind] + list(cols.values()))


check("دليلٌ على وحدةٍ يُقبل", add(LISTER, P1) is None)
check("وعلى وحدةٍ ثانيةٍ لنفس المُعلِن يُقبل — الدليلُ على الوحدة لا عليه",
      add(LISTER, P2) is None)
check("ودليلٌ ثانٍ لنفس الزوج يُرفض",
      add(LISTER, P1) == UNIQUE_VIOLATION, str(add(LISTER, P1)))
check("ومُعلِنٌ غيرُ مسجَّلٍ يُرفض",
      add("68000000-0000-4000-8000-0000000000ff", P2) == FK_VIOLATION)


print("\n=== 2. ستةٌ تُقبل سواءً، بلا سلّمٍ ولا أولويةِ طابور ===")

labels = {r[0] for r in q(
    "select unnest(enum_range(null::verification.evidence_document_kind))::text")}
check("المستنداتُ الستة قيمةٌ مُعدّة", labels == set(SIX_DOCUMENTS), str(labels))

# **ولا سلّم**: لا عمودَ ترتيبٍ ولا وزنٍ ولا أفضلية. والفحصُ على البنية لا على
# النية: عمودٌ اسمُه `priority` أو `rank` أو `weight` هو السلّمُ بتسميةٍ أخرى.
cols = {r[0] for r in q(
    """select a.attname from pg_attribute a join pg_class c on c.oid = a.attrelid
       join pg_namespace n on n.oid = c.relnamespace
       where n.nspname = 'verification' and c.relname = 'ownership_evidence'
         and a.attnum > 0 and not a.attisdropped""")}
check("ولا عمودَ ترتيبٍ ولا وزنٍ للمستند",
      not (cols & {"priority", "rank", "weight", "strength", "tier", "score"}), str(cols))

# وكلُّ واحدٍ منها يُقبل بنفس الطريق: لا نوعَ يحتاج حقلاً زائداً ولا يُرفض.
rejected = []
for i, kind in enumerate(SIX_DOCUMENTS):
    with owner.cursor() as c:
        c.execute(
            """insert into catalog.property
                   (owner_id, type, markaz, area_size, area_unit, location)
               values (%s, 'apartment', 'الزقازيق', 100, 'sqm',
                       st_setsrid(st_makepoint(31.5, 30.58), 4326)::geography)
               returning id""", (OTHER,))
        p = c.fetchone()[0]
    if add(OTHER, p, kind) is not None:
        rejected.append(kind)
check("والستةُ تُقبل سواءً بلا استثناء", not rejected, str(rejected))


print("\n=== 3. ملكيةُ العداد شرطٌ عامٌّ مستقل ===")

kinds = {r[0] for r in q("select unnest(enum_range(null::verification.meter_kind))::text")}
check("وثلاثةُ عدّادات، وواحدٌ يكفي", kinds == {"electricity", "gas", "water"}, str(kinds))

rels = {r[0] for r in q("select unnest(enum_range(null::verification.meter_relation))::text")}
check("وصلةُ العداد قيمةٌ مُعدّة لا نصٌّ حرّ", rels == set(RELATIONS), str(rels))
check("وفيها «غريب»", "stranger" in rels)

with owner.cursor() as c:
    c.execute(
        """insert into catalog.property (owner_id, type, markaz, area_size, area_unit, location)
           values (%s, 'apartment', 'الزقازيق', 90, 'sqm',
                   st_setsrid(st_makepoint(31.5, 30.58), 4326)::geography) returning id""",
        (OTHER,))
    P_NO_METER = c.fetchone()[0]

check("ودليلٌ بلا عدّادٍ ولا استثناءٍ يُرفض",
      add(OTHER, P_NO_METER, meter_kind=None, meter_holder_name=None,
          meter_relation=None) == CHECK_VIOLATION)

# **والأراضي مستثناة** — عقارٌ بلا عدّادٍ مستقل لا يُطالَب به.
check("وأرضٌ تمرّ بلا عداد",
      add(LISTER, LAND, meter_exempt=True, meter_kind=None,
          meter_holder_name=None, meter_relation=None) is None)

with owner.cursor() as c:
    c.execute(
        """insert into catalog.property (owner_id, type, markaz, area_size, area_unit, location)
           values (%s, 'apartment', 'الزقازيق', 95, 'sqm',
                   st_setsrid(st_makepoint(31.5, 30.58), 4326)::geography) returning id""",
        (OTHER,))
    P_STRANGER = c.fetchone()[0]
check("وعدّادٌ باسم غريبٍ يُقبل تخزيناً — التحويلُ للمراجعة لا الرفضُ الآلي",
      add(OTHER, P_STRANGER, meter_holder_name="اسمٌ غريب",
          meter_relation="stranger") is None)
check("ويبقى معلّقاً لا مقبولاً",
      val("""select decision::text from verification.ownership_evidence
             where property_id = %s""", (P_STRANGER,)) == "pending")


print("\n=== 4. وreviewer_rule إلزاميٌّ على القرار لا اختياري ===")

EV1 = val("select id from verification.ownership_evidence where property_id = %s", (P1,))

check("قرارٌ بلا قاعدةٍ مكتوبةٍ يُرفض",
      attempt("""update verification.ownership_evidence
                 set decision = 'approved', decided_by = %s, decided_at = now()
                 where id = %s""", (REVIEWER, EV1)) == CHECK_VIOLATION)
check("وقاعدةٌ فارغةٌ تُرفض كذلك",
      attempt("""update verification.ownership_evidence
                 set decision = 'approved', reviewer_rule = '   ',
                     decided_by = %s, decided_at = now()
                 where id = %s""", (REVIEWER, EV1)) == CHECK_VIOLATION)
check("والرفضُ يحتاجها كذلك، لا القبولُ وحده",
      attempt("""update verification.ownership_evidence
                 set decision = 'rejected', decided_by = %s, decided_at = now()
                 where id = %s""", (REVIEWER, EV1)) == CHECK_VIOLATION)


print("\n=== 5. وEvidenceApproved مَخرَجٌ مرصود ===")

before = val("select count(*) from event where type = 'evidence.approved'")
with owner.cursor() as c:
    c.execute("select set_config('app.user_id', %s, false)", (REVIEWER,))
    c.execute(
        """update verification.ownership_evidence
           set decision = 'approved',
               reviewer_rule = 'سندٌ مسجّلٌ وعدّادٌ باسم المُعلِن — القاعدة: المطابقةُ التامة',
               decided_by = %s, decided_at = now()
           where id = %s""", (REVIEWER, EV1))
after = val("select count(*) from event where type = 'evidence.approved'")
check("القبولُ ينشر الحدث", after == before + 1, f"{before} → {after}")

payload = val("""select payload from event where type = 'evidence.approved'
                 order by id desc limit 1""") or {}
check("وحِملُه بالحقول المعلنة في §6",
      set(payload) == {"schema_version", "lister_id", "property_id", "reviewer_id", "at"},
      str(sorted(payload)))
check("ويحمل الزوجَ والمراجِع",
      payload.get("lister_id") == LISTER and payload.get("reviewer_id") == REVIEWER,
      str(payload))

# **ولا شارةَ توثيقٍ ولا مستوى في أي مخرَج** — `listings` يستهلك قيمةً واحدة:
# مقبولٌ أو لا (`ARCHITECTURE.md` §4 الحدّ الثالث).
check("ولا شارةَ ولا مستوىً في الحِمل",
      not (set(payload) & {"level", "badge", "verified", "verification_level", "score"}),
      str(sorted(payload)))

rejection = val("select count(*) from event where type = 'evidence.rejected'")
check("والرفضُ لا يُنشر حدثاً — `listings` لا يرى إلا المقبول", rejection == 0, str(rejection))


print("\n=== 6. والقرارُ للمراجِع، والقراءةُ لصاحبها ===")

svc = _connect("akar_verification", os.environ.get("SERVICE_DB_PASSWORD", ""),
               options="-c search_path=pg_catalog")
svc.autocommit = True


def svc_count(actor):
    with svc.cursor() as c:
        c.execute("select set_config('app.user_id', %s, false)", (actor,))
        c.execute("select count(*) from verification.ownership_evidence where id = %s", (EV1,))
        return c.fetchone()[0]


check("المُعلِنُ يرى دليلَه", svc_count(LISTER) == 1, str(svc_count(LISTER)))
check("ومُعلِنٌ آخر لا يراه", svc_count(OTHER) == 0, str(svc_count(OTHER)))
check("والمراجِعُ يراه", svc_count(REVIEWER) == 1, str(svc_count(REVIEWER)))

print("\n" + "=" * 48)
print(f"نجح {ok} · فشل {fail}")
raise SystemExit(1 if fail else 0)
