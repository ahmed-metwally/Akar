#!/usr/bin/env bash
# العميلُ المولَّد هو الطريقُ الوحيد للخادم (تذكرة 03):
# «نداءٌ مكتوبٌ بيد يفشل في فحصٍ لا في الإنتاج».
#
# فهذا هو ذلك الفحص: لا `fetch` ولا عميلُ HTTP آخر خارج `src/lib/api/`، ولا
# عنوانٌ مطلقٌ مكتوبٌ في الكود — عنوانُ الـ Gateway يُقرأ من بيئة الخادم وحدها.
set -euo pipefail

cd "$(dirname "$0")/.."

status=0

report() {
  echo "فشل: $1" >&2
  status=1
}

# نداءٌ شبكيٌّ خارج حدّ العميل.
offenders="$(grep -rnE '\b(fetch|axios|XMLHttpRequest)\s*\(' src \
  --include='*.ts' --include='*.tsx' \
  | grep -v '^src/lib/api/' \
  | grep -vE '\.test\.(ts|tsx):' || true)"

if [ -n "$offenders" ]; then
  echo "$offenders" >&2
  report "نداءٌ شبكيٌّ مكتوبٌ بيد خارج src/lib/api/"
fi

# عنوانٌ مطلقٌ مكتوبٌ في الكود. والروابطُ الداخلية نسبية، فأيُّ http(s) هنا خطأ —
# إلا فضاءَ أسماء SVG وXLink، فهما مُعرِّفان لا عنوانان يُنادى عليهما، وواجهةٌ
# موبايل أولاً تحمل أيقوناتٍ مضمَّنة. وحدُّ العميل مستثنىً كما استُثني من fetch:
# `schema.d.ts` مولَّدٌ لا يُحرَّر، فوصفٌ في العقد يحمل عنواناً لا يصحّ أن يُقفل
# بوّابةً لا سبيلَ إلى إرضائها.
hardcoded="$(grep -rnE 'https?://' src \
  --include='*.ts' --include='*.tsx' \
  | grep -v '^src/lib/api/' \
  | grep -vE '\.test\.(ts|tsx):' \
  | grep -vE 'xmlns(:xlink)?=|xlink:href=' || true)"

if [ -n "$hardcoded" ]; then
  echo "$hardcoded" >&2
  report "عنوانٌ مطلقٌ مكتوبٌ في الكود — يُقرأ من بيئة الخادم لا يُكتب"
fi

if [ "$status" -eq 0 ]; then
  echo "لا نداءَ شبكيّاً خارج حدّ العميل المولَّد، ولا عنوانَ مكتوباً بيد."
fi

exit "$status"
