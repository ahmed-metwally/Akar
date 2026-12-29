#!/usr/bin/env bash
# العميلُ المولَّد هو الطريقُ الوحيد للخادم (تذكرة 03):
# «نداءٌ مكتوبٌ بيد يفشل في فحصٍ لا في الإنتاج».
#
# فهذا هو ذلك الفحص: لا `fetch` ولا عميلُ HTTP آخر خارج `src/lib/api/`، ولا
# عنوانٌ مطلقٌ مكتوبٌ في الكود — عنوانُ الـ Gateway يُقرأ من بيئة الخادم وحدها.
set -euo pipefail

# جذرُ الفحص: مجلدُ العميل افتراضاً، ويُمرَّر غيرُه ليُختبَر الحارسُ نفسُه على مادةٍ
# مُصطنَعة — فحارسٌ بلا اختبارٍ يُصدَّق على ظنٍّ لا على دليل.
cd "${1:-$(dirname "$0")/..}"

status=0

report() {
  echo "فشل: $1" >&2
  status=1
}

# نداءٌ شبكيٌّ خارج حدّ العميل.
offenders="$(grep -rnE '\b(fetch|axios|XMLHttpRequest)\s*\(' src \
  --include='*.ts' --include='*.tsx' \
  | grep -v '^src/lib/api/client\.ts:' \
  | grep -v '^src/lib/api/schema\.d\.ts:' \
  | grep -vE '\.test\.(ts|tsx):' || true)"

if [ -n "$offenders" ]; then
  echo "$offenders" >&2
  report "نداءٌ شبكيٌّ مكتوبٌ بيد خارج src/lib/api/"
fi

# عنوانٌ مطلقٌ مكتوبٌ في الكود. والروابطُ الداخلية نسبية، فأيُّ http(s) هنا خطأ.
#
# وفضاءُ أسماء SVG وXLink **يُنزَع من السطر** لا يُسقِط السطر: إسقاطُ السطر يُخفي
# عنواناً حقيقياً يجاوره، وأيقونةٌ مضمَّنةٌ في سطرٍ واحد هي الشكلُ المعتاد في JSX.
#
# والمستثنى من حدّ العميل هو **الملفُّ المولَّد وحده** لا المجلد: `client.ts` مكتوبٌ
# بيد وفيه يُضبَط `baseUrl`، فاستثناؤه يفتح الباب الذي وُضع هذا الفحص ليغلقه.
#
# **والنطاقُ ليس `src` وحدها**: `next.config.ts` يحمل `rewrites()` و`headers()`
# و`images.remotePatterns` — وكلُّها تُنشئ نداءً من الخادم أو من المتصفح إلى
# عنوانٍ مكتوب. جُرِّب: إضافةُ إعادةِ توجيهٍ إلى خدمةٍ خلف البوّابة في
# `next.config.ts` كانت تمرّ خضراء. وكذلك `instrumentation.ts` و`middleware.ts`:
# كلاهما يعمل على الخادم قبل أيِّ صفحة.
# **ووصلةٌ خارجيةٌ تُعرَض لإنسان ليست مقصدَ نداء.** الفاصلُ هنا بالدور لا بالملف:
# ما يحرسه الفحصُ هو أين يكلّم العميلُ خادمَه — `fetch` و`baseUrl` وما يُبنى منهما —
# لا عنوانٌ في `<a href>` يفتحه الزائرُ في موقعٍ ليس بوّابتَنا.
#
# **والنزعُ مشروطٌ بمضيفٍ معلَنٍ أدناه، لا بـ`href` جملةً**: تجاهلُ كلِّ `href` يُسقط
# عنوانَ بوّابةٍ لو كُتب في وصلةٍ يوماً. **فمضيفٌ غيرُ معلَنٍ يبقى مرصوداً**، ومَن
# يضيف وصلةً خارجيةً يُعلنها هنا — فالقائمةُ تُقرأ وتُراجَع.
#
# و`s2maps.eu` إسنادُ صور `Sentinel-2 cloudless` **الواجبُ بـCC BY 4.0** (انظر صدر
# `src/components/EgyptMap.tsx`): حذفُه مخالفةُ رخصة، فلا يُقدَّم عليه حارس.
# و`wa.me` مقصدُ الباحث حين يضغط «واتساب» (تذكرة 263): **يفتحه إنسانٌ في
# تطبيقٍ ليس بوّابتَنا**، فهو من صنف الوصلة الخارجية لا من صنف النداء. وهو
# مكتوبٌ في `client.ts` ثابتاً لا في `href=`، فيُنزَع بالمضيف لا بالصيغة.
#
# **والنزعُ يشترط أن ينتهي المضيفُ عنده**: `/` ثم اقتباسٌ أو شرطةٌ مائلةٌ
# خلفية. ومحاولةٌ أولى نزعت المضيفَ أينما ورد، **فابتلعت `s2maps.eu` من داخل
# `s2maps.eu.evil.com`** فصار ما بقي بلا `https://` ومرّ — وأمسكها اختبارُ
# هذا الحارس نفسِه. فمضيفٌ يبدأ بالمعلَن ويزيد عليه يبقى مرصوداً.
EXTERNAL_LINK_HOSTS='s2maps\.eu|wa\.me'

CONFIG_FILES=()
for candidate in next.config.ts next.config.mjs next.config.js \
                 instrumentation.ts middleware.ts src/middleware.ts; do
  [ -f "$candidate" ] && CONFIG_FILES+=("$candidate")
done

hardcoded="$(grep -rnE 'https?://' src "${CONFIG_FILES[@]}" \
  --include='*.ts' --include='*.tsx' --include='*.mjs' --include='*.js' \
  | grep -v '^src/lib/api/schema\.d\.ts:' \
  | grep -vE '\.test\.(ts|tsx):' \
  | sed -E 's#(xmlns(:xlink)?|xlink:href)="https?://[^"]*"##g' \
  | sed -E "s#href=\"https?://($EXTERNAL_LINK_HOSTS)(/[^\"]*)?\"##g" \
  | sed -E "s#https?://($EXTERNAL_LINK_HOSTS)/([\"'\`])#\2#g" \
  | grep -E 'https?://' || true)"

if [ -n "$hardcoded" ]; then
  echo "$hardcoded" >&2
  report "عنوانٌ مطلقٌ مكتوبٌ في الكود — يُقرأ من بيئة الخادم لا يُكتب"
fi

if [ "$status" -eq 0 ]; then
  echo "لا نداءَ شبكيّاً خارج حدّ العميل المولَّد، ولا عنوانَ مكتوباً بيد."
fi

exit "$status"
