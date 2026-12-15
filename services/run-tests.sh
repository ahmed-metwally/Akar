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

# Runtime tests need the service project on the path and no database.
PYTHONPATH="$PWD:$PWD/identity" python tests/test_service_runtime.py
