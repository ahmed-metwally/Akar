"""يوصل مسارَ المستند من طرفه إلى طرفه بمستنداتٍ مخلَّقة.

موافقةٌ ← سجلُّ تحقّق ← مستندٌ مخزَّن ← ويصير للوحة المراجعة ورقةٌ تُفتح.

**ومنفصلٌ عن `db/seed_demo.py` بقصد**: ذاك يبذر العقاراتِ والإعلاناتِ والإثبات،
وهذا يملأ ما تحته — **وفصلُهما يمنع تصادمَ جلستين على ملفٍّ واحد** (`AGENTS.md`).

**وصالحٌ لإعادة التشغيل** على نفس القاعدة بنفس النتيجة (تذكرة #230): الموافقةُ
وسجلُّ التحقق `on conflict do nothing`، والمستندُ لا يُعاد تخزينُه لمن له مستندٌ
من نوعه.

    python db/fixtures/make_synthetic_documents.py --out .devstore/fixtures
    python db/fixtures/seed_documents.py

**واتصالان بقصد**: الموافقةُ وسجلُّ التحقق يُودَعان بدور المالك لأن جداولهما
«بالدوالّ فقط» ولا صلاحيةَ لدور التطبيق عليها؛ والمستندُ يُخزَّن **بدور التطبيق
وبهوية المالك على الاتصال** — وهو المسارُ الحقيقي، فيُفحص كما سيجري.
"""
import json
import os
import sys
from pathlib import Path

import psycopg2

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "services"))
from _shared import dev_document_store as dev_store  # noqa: E402

FIXTURES = Path(os.environ.get("DEV_DOCUMENT_FIXTURES", ".devstore/fixtures"))
KINDS = ("national_id_front", "national_id_back", "ownership_proof")


def conn(user, password):
    return psycopg2.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=os.environ.get("DB_PORT", "5433"),
        user=user,
        password=password,
        dbname=os.environ.get("DB_NAME", "akar"),
    )


def main():
    man = FIXTURES / "manifest.json"
    if not man.exists():
        sys.exit(
            f"لا نماذجَ في {FIXTURES} — شغّل make_synthetic_documents.py أولاً."
        )
    files = {
        (e["person"], e["kind"]): Path(e["path"])
        for e in json.loads(man.read_text(encoding="utf-8"))
    }
    people = sorted({p for p, _ in files})

    owner = conn("postgres", os.environ.get("POSTGRES_PASSWORD", ""))
    owner.autocommit = True
    app = conn(
        os.environ.get("APP_DB_USER", "akar_app"),
        os.environ.get("APP_DB_PASSWORD", ""),
    )

    with owner.cursor() as c:
        c.execute("select verification.current_retention_policy()")
        policy = c.fetchone()[0]
        # المُعلِنون الذين لهم إثباتُ ملكيةٍ قائم: هم مَن تحتاجهم اللوحة.
        c.execute(
            """select distinct e.lister_id, u.display_name
               from verification.ownership_evidence e
               join identity.app_user u on u.id = e.lister_id
               order by 2"""
        )
        listers = c.fetchall()

    if not listers:
        sys.exit("لا إثباتَ ملكيةٍ في القاعدة — شغّل db/seed_demo.py أولاً.")

    stored = skipped = 0
    for i, (lister_id, display) in enumerate(listers):
        person = people[i % len(people)]
        with owner.cursor() as c:
            c.execute(
                """insert into verification.consent (user_id, kind, policy_version)
                   values (%s, 'document_retention', %s)
                   on conflict do nothing""",
                (lister_id, policy),
            )
            c.execute(
                """select id from verification.verification
                   where user_id = %s and level = 'identity' limit 1""",
                (lister_id,),
            )
            row = c.fetchone()
            if row:
                ver_id = row[0]
            else:
                c.execute(
                    """insert into verification.verification
                         (user_id, level, status, document_hash, liveness_passed,
                          name_matched)
                       values (%s, 'identity', 'pending', %s, true, true)
                       returning id""",
                    (lister_id, f"synthetic:{person}"),
                )
                ver_id = c.fetchone()[0]
            c.execute(
                "select kind from verification.verification_document"
                " where verification_id = %s",
                (ver_id,),
            )
            have = {r[0] for r in c.fetchall()}

        for kind in KINDS:
            if kind in have:
                skipped += 1
                continue
            src = files.get((person, kind))
            if src is None or not src.exists():
                continue
            meta = dev_store.put(src.read_bytes())
            with app.cursor() as c:
                c.execute("select set_config('app.user_id', %s, true)", (str(lister_id),))
                c.execute(
                    "select verification.store_verification_document("
                    "%s, %s::document_kind, %s, %s, %s, %s, %s)",
                    (ver_id, kind, meta["storage_path"], meta["content_hash"],
                     psycopg2.Binary(meta["wrapped_key"]), meta["key_ref"],
                     meta["byte_size"]),
                )
            app.commit()
            stored += 1

    print(f"مُعلِنون: {len(listers)} · مستنداتٌ خُزِّنت: {stored} · موجودةٌ سلفاً: {skipped}")
    print("وكلُّها نماذجُ اختبارٍ موسومةٌ على وجهها.")


if __name__ == "__main__":
    main()
