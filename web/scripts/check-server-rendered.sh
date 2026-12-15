#!/usr/bin/env bash
# فحصٌ على الناتج لا على الإعداد (تذكرة 03).
#
# «يُفهرَس ما يُعرض من الخادم» ليس إعداداً يُقرأ بل حقيقةٌ في الـ HTML المُنتَج:
# فالفحص يفتح ناتجَ البناء ويتأكد أن نصَّ الصفحة فيه، وأن اللغة والاتجاه عليها،
# وأن عنوانَ الـ Gateway لم يتسرّب إلى حزمة المتصفح.
set -euo pipefail

cd "$(dirname "$0")/.."

HTML=".next/server/app/index.html"

if [ ! -f "$HTML" ]; then
  echo "لا ناتجَ بناء: $HTML — شغّل: npm run build" >&2
  exit 1
fi

fail() {
  echo "فشل: $1" >&2
  exit 1
}

grep -q 'lang="ar"' "$HTML" || fail "الناتج لا يحمل lang=\"ar\""
grep -q 'dir="rtl"' "$HTML" || fail "الناتج لا يحمل dir=\"rtl\""

# نصُّ الصفحة نفسه في الـ HTML، فمحرّكُ البحث يقرؤه بلا تشغيل جافاسكربت.
grep -q 'لا إعلانات معروضة بعد' "$HTML" || fail "نصُّ الصفحة غير معروضٍ من الخادم"
grep -q 'احفظ هذا البحث' "$HTML" || fail "مخرجُ حالة «لا نتائج» غير معروضٍ من الخادم"
grep -q 'مِلْك' "$HTML" || fail "اسمُ المنصة غير معروضٍ من الخادم"

# ولا سرَّ في العميل: ما يصل المتصفح مقروءٌ لمن فتح أدوات المطوّر، فعنوانُ
# الـ Gateway يبقى في الخادم. يُفحص على الحزمة المُنتَجة لا على الإعداد.
if [ -d ".next/static" ]; then
  if grep -rql "GATEWAY_BASE_URL" .next/static 2>/dev/null; then
    fail "اسمُ متغيّر عنوان الـ Gateway ظهر في حزمة المتصفح"
  fi
  if [ -n "${GATEWAY_BASE_URL:-}" ] && grep -rqlF "$GATEWAY_BASE_URL" .next/static 2>/dev/null; then
    fail "عنوانُ الـ Gateway ظهر في حزمة المتصفح"
  fi
fi

echo "الناتج معروضٌ من الخادم، عربيٌّ من اليمين لليسار، ولا عنوانَ Gateway في حزمة المتصفح."
