#!/usr/bin/env bash
# يشغّل اختبارات الطبقة الوسيطة على القاعدة المحلية.
# يفترض أن db/apply.sh جرى بنجاح (أي أن RLS نافذ).
set -euo pipefail
cd "$(dirname "$0")"
[ -f ../.env ] || { echo "لا يوجد .env في جذر المستودع"; exit 1; }
set -a; . ../.env; set +a
export PYTHONPATH="$PWD:$PWD/tests"
python tests/test_db_identity.py
python tests/test_document_retention.py
python tests/test_service_schemas.py
python tests/test_identity_schema.py
python tests/test_verification_schema.py
python tests/test_markaz_lexicon.py
python tests/test_tunable_values.py
python tests/test_village_lexicon.py
python tests/test_tabi_normalization.py

# مسارُ قراءة الإعلانات: يحتاج القاعدةَ ومشروعَ الوحدة على المسار.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_listing_read.py

# **عقودُ الأحداث وOutbox**: الناقلُ هو Postgres نفسُه (MELK-0043)، فما يُختبر
# أن الوصولَ لا يهمّ — نفسُ المعاملة، ومفتاحُ إبطالٍ من event_id، ولا تصريفَ
# قبل الأرشفة (#38).
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_outbox_and_contracts.py

# الإدخالُ الإداري: أثرٌ لا يُفلت، وبوّابةُ ملكيةٍ لا تُتجاوز.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_admin_entry.py

# The inter-service client needs neither a database nor a service project.
python tests/test_service_client.py

# Runtime tests need the service project on the path and no database.
PYTHONPATH="$PWD:$PWD/identity" python tests/test_service_runtime.py

# The Gateway owns no schema, so its tests must never reach Postgres.
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_gateway.py

# The interface contract: fails on any difference that was not deposited.
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_contract.py
