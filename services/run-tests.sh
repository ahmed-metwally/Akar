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

# الإدخالُ الإداري: أثرٌ لا يُفلت، وبوّابةُ ملكيةٍ لا تُتجاوز.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_admin_entry.py

# مسارُ قراءة الإعلانات: يحتاج القاعدةَ ومشروعَ الوحدة على المسار.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_listing_read.py

# الإدخالُ الإداري: أثرٌ لا يُفلت، وبوّابةُ ملكيةٍ لا تُتجاوز.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_admin_entry.py

# بوّابةُ النشر: حدٌّ نافذٌ في القاعدة لا نيّةٌ في طبقة خدمة. ويحتاج
# `verification` على المسار للمطابقة الآلية.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/verification:$PWD/tests" \
  python tests/test_publish_path.py

# دورةُ حياة الإعلان: الحالاتُ الثمانُ، والفترةُ السوقية سلسلةً، والنبضةُ بقفلةٍ
# في اتجاهٍ واحد. وأثرُ الردّ على الحالة في القاعدة لا في التطبيق.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" \
  python tests/test_listing_lifecycle.py

# شجرةُ مصر الإدارية: كاملةٌ ومُتّسقةٌ، وعدُّها مُجمَّعٌ صعوداً.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_areas.py

# حدودُ مصر: الاشتقاقُ من الدبوس، وGeoJSON للخريطة. **يعمل في وضعين ويقول
# أيَّهما**: بلا هندسةٍ يفحص البنيةَ وحدَها، فالمضلّعاتُ ليست في الهجرات
# (٧٫٢ مليون نقطة) بل يملؤها db/reference/load_boundaries.py.
PYTHONPATH="$PWD:$PWD/catalog_listings:$PWD/tests" python tests/test_boundaries.py

# The inter-service client needs neither a database nor a service project.
python tests/test_service_client.py

# Runtime tests need the service project on the path and no database.
PYTHONPATH="$PWD:$PWD/identity" python tests/test_service_runtime.py

# The Gateway owns no schema, so its tests must never reach Postgres.
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_gateway.py

# The interface contract: fails on any difference that was not deposited.
PYTHONPATH="$PWD:$PWD/gateway" python tests/test_contract.py
