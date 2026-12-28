"""نسخةُ سياسة احتفاظٍ للتطوير المحلي — حتى يعمل رفعُ المستند على قاعدةٍ جديدة.

**رفعُ أيِّ مستندٍ يحتاج نسخةً سارية**: `grant_document_retention_consent`
(`verification/0009`) تمنح الموافقةَ على `current_retention_policy()`، و
`consent.policy_version` غيرُ فارغ. **ولا هجرةَ ولا بذرةَ تُدخلها**: السياسةُ
«نصٌّ معلن لا يُكتب إلا بدور المالك خارج التطبيق» (`db/migrations/0005`). فكان
كلُّ رفعٍ على قاعدةٍ أُعيد بناؤها يسقط بـ`null value in column policy_version`.

**وهذه ليست تلك السياسة**: نسخةٌ اسمُها `dev-local` وبصمتُها بصمةُ نصٍّ يقول إنها
للتطوير. وتُدخَل **فقط إن لم تكن نسخةٌ سارية** — فنسخةٌ حقيقيةٌ أدخلها صاحبُ
المنتج لا تُمَسّ ولا تُنسَخ. **وعلى قاعدةٍ محليةٍ وحدها**: مضيفٌ غيرُ محليٍّ
يُرفض قبل الاتصال، فلا تصل نسخةُ تطويرٍ إلى قاعدةٍ مشتركة بخطأٍ في `.env`.

    python db/fixtures/dev_retention_policy.py

صالحٌ لإعادة التشغيل، ويطبع ما فعل.
"""
import hashlib
import os
import sys

import psycopg2

VERSION = "dev-local"
TEXT = "سياسة احتفاظ تجريبية للتطوير المحلي فقط — ليست السياسة المعلنة"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


def main() -> int:
    host = os.environ.get("DB_HOST", "localhost")
    if host not in LOCAL_HOSTS:
        print(f"سياسةُ التطوير لا تُدخَل على مضيفٍ غيرِ محلي ({host}) — تُركت.")
        return 1

    conn = psycopg2.connect(
        host=host,
        port=os.environ.get("DB_PORT", "5433"),
        dbname=os.environ.get("DB_NAME", "akar"),
        user=os.environ.get("MIGRATION_DB_USER", "postgres"),
        password=os.environ.get(
            "MIGRATION_DB_PASSWORD", os.environ.get("POSTGRES_PASSWORD", "")
        ),
    )
    with conn, conn.cursor() as cur:
        cur.execute("select verification.current_retention_policy()")
        current = cur.fetchone()[0]
        if current:
            print(f"سياسةُ الاحتفاظ السارية: {current} — لا تغيير.")
            return 0
        # **ونسخةٌ سابقةٌ باسمها نُسخت** (اختبارٌ أدخل غيرَها): تُعاد ساريةً لا
        # يُدرَج صفٌّ ثانٍ بنفس المفتاح.
        cur.execute(
            """insert into verification.retention_policy (version, policy_hash)
               values (%s, %s)
               on conflict (version) do update set superseded_at = null""",
            (VERSION, hashlib.sha256(TEXT.encode("utf-8")).hexdigest()),
        )
    print(f"أُدخلت سياسةُ احتفاظٍ للتطوير: {VERSION} — ليست السياسةَ المعلنة.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
