#!/usr/bin/env bash
# فحصُ أن العميل المودَع هو ما يولّده العقد الآن.
#
# العميل مولَّد لا مكتوبٌ بيد (تذكرة 03)، فالملف المودَع ليس مصدراً يُحرَّر بل
# ناتجٌ يُعاد توليده. وهذا الفحص يفشل حين يُعدَّل العقد ولا يُعاد التوليد، لأن
# عميلاً مولَّداً من عقدٍ قديم يكسر شاشةً في يد مستخدم ولا يقول شيئاً قبلها.
#
# وخطأُ التوليد نفسه لا يُبتلَع: عقدٌ لا يُولَّد منه شيء يفشل الفحص برسالته هو،
# لا برسالة فرقٍ مضلِّلة.
set -euo pipefail

cd "$(dirname "$0")/.."

CONTRACT="../contracts/openapi.yaml"
DEPOSITED="src/lib/api/schema.d.ts"

if [ ! -f "$CONTRACT" ]; then
  echo "العقد غير موجود: $CONTRACT" >&2
  exit 1
fi

if [ ! -f "$DEPOSITED" ]; then
  echo "العميل المولَّد غير مودَع: $DEPOSITED — شغّل: npm run generate:client" >&2
  exit 1
fi

FRESH="$(mktemp -t schema-fresh-XXXXXX.d.ts)"
trap 'rm -f "$FRESH"' EXIT

if ! npx --no-install openapi-typescript "$CONTRACT" -o "$FRESH" >/dev/null; then
  echo "فشل توليد العميل من العقد — الخطأ أعلاه." >&2
  exit 1
fi

if [ ! -s "$FRESH" ]; then
  echo "التوليد أنتج ملفاً فارغاً من العقد: $CONTRACT" >&2
  exit 1
fi

if ! diff -u --strip-trailing-cr "$DEPOSITED" "$FRESH"; then
  echo "" >&2
  echo "العميل المودَع يفترق عن العقد. أعِد التوليد: npm run generate:client" >&2
  exit 1
fi

echo "العميل المودَع مطابقٌ للعقد."
