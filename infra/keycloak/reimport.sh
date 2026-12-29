#!/usr/bin/env bash
# يُعيد استيراد النطاق `melk` من `import/melk-realm.json` — **ويمسح حساباتِ التطوير كلَّها**.
#
# لماذا يلزم: `--import-realm` يتجاهل نطاقاً موجوداً (IGNORE_EXISTING)، فتعديلُ الملف
# لا يصل Keycloak القائم. والإعادةُ هنا إسقاطُ قاعدة `keycloak` وإنشاؤها من جديد.
#
# **ولا يعمل إلا على قاعدةٍ محلية**: إسقاطُ قاعدة Keycloak في نشرةٍ حقيقية يمحو كلَّ
# حسابٍ وكلمةِ مرور. وصفوفُ `identity.app_user` لا تُمسّ — فحسابٌ أُعيد تسجيلُه يأخذ
# معرّفاً جديداً، وصفُّه القديمُ يبقى يتيماً في قاعدة التطوير.
set -euo pipefail
cd "$(dirname "$0")/../.."
# DB_HOST الممرَّرُ يغلب .env: الحارسُ أدناه يفحص ما سيُستعمل فعلاً.
h="${DB_HOST-}"; set -a; . ./.env; set +a; [ -n "$h" ] && export DB_HOST="$h"

case "${DB_HOST:-localhost}" in
  localhost|127.0.0.1) ;;
  *) echo "يرفض: DB_HOST=${DB_HOST} ليس محلياً"; exit 1 ;;
esac

echo "── إيقافُ Keycloak"
docker compose stop keycloak >/dev/null
echo "── إسقاطُ قاعدة keycloak وإنشاؤها"
docker exec -e PGPASSWORD="$POSTGRES_PASSWORD" akar-db psql -U postgres -q \
  -c "drop database if exists keycloak with (force);" -c "create database keycloak;"
echo "── تشغيلُه باستيرادٍ جديد"
docker compose up -d keycloak >/dev/null
for _ in $(seq 1 60); do
  curl -fsS -o /dev/null "${KEYCLOAK_ISSUER:-http://localhost:8080/realms/melk}/.well-known/openid-configuration" 2>/dev/null \
    && { echo "النطاقُ melk مستورَدٌ من جديد."; exit 0; }
  sleep 2
done
echo "Keycloak لم يُجب بعد دقيقتين — انظر: docker logs akar-keycloak"; exit 1
