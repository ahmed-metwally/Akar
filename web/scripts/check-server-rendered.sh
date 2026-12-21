#!/usr/bin/env bash
# فحصٌ على ما يُسلَّم لا على الإعداد (تذكرة 03).
#
# «يُفهرَس ما يُعرض من الخادم» ليس إعداداً يُقرأ بل حقيقةٌ فيما يصل المتصفح.
# فالفحص **يبني، ثم يشغّل، ثم يطلب كلَّ مسارٍ يُراد فهرستُه**، ويؤكد على ما
# سلّمه الخادم فعلاً — لا على ملفٍّ ساكنٍ في `.next`، لأن ذلك الملف لا يُنتَج
# أصلاً لصفحةٍ تقرأ بيانات (`force-dynamic`)، وهي بالضبط صفحةُ القائمة وصفحةُ
# الإعلان اللتان يعنيهما MELK-0029.
#
# ويفحص التسرُّب على الـ HTML المُسلَّم أولاً، لأن Next يُدرج حمولةَ مكوّنات الخادم
# فيه (`self.__next_f`): فقيمةٌ في مكوّنِ خادمٍ تصل المتصفح ولا تظهر في
# `.next/static` بحال. وحمولةُ الـ `.rsc` المُسبَقة تُفحص كذلك، وهي تخصّ الصفحات
# الساكنة وحدها — الديناميكيةُ لا تُنتج ملفَّ `.rsc`، وتغطيتُها من المُسلَّم.
set -euo pipefail

# دلالاتُ بايت: حدودُ الكلمات وصنفُ المَحارف تختلف بين C و UTF-8، فكان الحكمُ
# يختلف بين CI وجهاز المطوّر على نفس الصفحة.
export LC_ALL=C

cd "$(dirname "$0")/.."

fail() {
  echo "فشل: $1" >&2
  exit 1
}

# المساراتُ المُراد فهرستُها. والجمعُ مقصود: البندُ في التذكرة جمعٌ، ولكلٍّ من
# المشتري والمستأجر عنوانُه.
ROUTES=("/" "/listings" "/listings?purpose=rent" "/saved" "/about" "/contact")


# قيمةُ عنوان الـ Gateway تُقرأ من الصدفة، وإلا من ملفات البيئة التي يقرؤها Next
# وقتَ البناء — فتشغيلُ المطوّر المكتوب في README يضعها في .env.local لا في
# الصدفة، والفحصُ الذي يتخطّى حينها هو فحصٌ لا يحرس شيئاً.
#
# والقراءةُ بمحلِّلٍ مُختبَر لا بـ grep: تعليقٌ في آخر السطر يُفسد الإبرةَ فيمرّ
# الفحصُ على تسرُّبٍ قائم.
GATEWAY_VALUE="${GATEWAY_BASE_URL:-}"
if [ -z "$GATEWAY_VALUE" ]; then
  GATEWAY_VALUE="$(node scripts/read-env.mjs --value GATEWAY_BASE_URL)"
fi
if [ -z "$GATEWAY_VALUE" ]; then
  fail "GATEWAY_BASE_URL غير مضبوط لا في الصدفة ولا في ملفات البيئة — ولا يصحّ أن يتخطّى فحصُ التسرُّب"
fi

# إبَرُ التسرُّب في موضعٍ واحد: نسختان تعني أن إضافةً لإحداهما تفقد التغطيةَ في الأخرى.
NEEDLES=(
  "${GATEWAY_VALUE}|عنوانُ الـ Gateway"
  "GATEWAY_BASE_URL|اسمُ متغيّر عنوان الـ Gateway"
)

# ولا يُسمّى عنوانُ الـ Gateway بالبادئة العامة بحال: ما يحملها يُستبدَل حرفيّاً في
# حزمة المتصفح. والفحصُ على **وجود المفتاح** لا على قيمته — فقيمةُ متغيّرٍ عامٍّ في
# الحزمة سلوكُه المقصود لا تسرُّب.
PUBLIC_GATEWAY_KEYS="$(node scripts/read-env.mjs --keys-matching '^NEXT_PUBLIC_.*GATEWAY')"
if [ -n "$PUBLIC_GATEWAY_KEYS" ]; then
  echo "$PUBLIC_GATEWAY_KEYS" >&2
  fail "عنوانُ الـ Gateway مُسمّىً بالبادئة العامة — ما يحملها يصل المتصفح"
fi

WORK="$(mktemp -d -t served-XXXXXX)"
SERVER_PID=""

cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

# البناءُ من داخل الفحص: فحصٌ يقرأ بناءً قديماً يُبارك ما لم يُبنَ. وسجلُّه في
# المجلد المؤقت لا في مسارٍ مشترك ثابت.
BUILD_LOG="${WORK}/build.log"
GATEWAY_BASE_URL="$GATEWAY_VALUE" npx --no-install next build >"$BUILD_LOG" 2>&1 || {
  tail -30 "$BUILD_LOG" >&2
  fail "البناء سقط"
}

[ -d ".next/static" ] || fail "لا حزمةَ متصفح لفحصها في .next/static"

PORT="$(node -e 'const s=require("node:net").createServer();s.listen(0,"127.0.0.1",()=>{process.stdout.write(String(s.address().port));s.close()})')"

START_LOG="${WORK}/start.log"
GATEWAY_BASE_URL="$GATEWAY_VALUE" npx --no-install next start -p "$PORT" >"$START_LOG" 2>&1 &
SERVER_PID=$!

ready=0
for _ in $(seq 1 40); do
  if curl -fsS -o /dev/null --max-time 5 "http://127.0.0.1:${PORT}/" 2>/dev/null; then
    ready=1
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    cat "$START_LOG" >&2
    fail "الخادم توقّف قبل أن يردّ"
  fi
  sleep 0.5
done
[ "$ready" -eq 1 ] || { cat "$START_LOG" >&2; fail "الخادم لم يردّ"; }

leak_scan() {
  local needle="$1" what="$2" where="$3" label="$4"
  if grep -qlF -- "$needle" "$where" 2>/dev/null; then
    fail "$what ظهر في $label"
  fi
}

index=0
for route in "${ROUTES[@]}"; do
  index=$((index + 1))
  served="${WORK}/served-${index}.html"

  curl -fsS -o "$served" --max-time 15 "http://127.0.0.1:${PORT}${route}" \
    || fail "الخادم لم يسلّم المسار: $route"
  [ -s "$served" ] || fail "المُسلَّم فارغٌ للمسار: $route"

  grep -q 'lang="ar"' "$served" || fail "المسار $route لا يحمل lang=\"ar\""
  grep -q 'dir="rtl"' "$served" || fail "المسار $route لا يحمل dir=\"rtl\""
  grep -q 'مِلْك' "$served" || fail "اسمُ المنصة غير معروضٍ من الخادم في: $route"

  # نصُّ الصفحة نفسه في المُسلَّم، بلا تشغيل جافاسكربت.
  case "$route" in
    "/saved")
      grep -q 'بحثي المحفوظ' "$served" || fail "نصُّ صفحة البحث المحفوظ غير معروضٍ من الخادم" ;;
    "/about")
      grep -q 'عن مِلْك' "$served" || fail "نصُّ صفحة التعريف غير معروضٍ من الخادم" ;;
    "/contact")
      grep -q 'تواصل معنا' "$served" || fail "نصُّ صفحة التواصل غير معروضٍ من الخادم" ;;
    "/")
      grep -q 'بوّابتك للعقار' "$served" || fail "عنوانُ الواجهة غير معروضٍ من الخادم"
      grep -q 'أبرزُ العقارات' "$served" || fail "أقسامُ الواجهة غير معروضةٍ من الخادم"
      # **الأبوابُ معروضةٌ من الخادم**: هي الفرزُ الأول، وصفحةٌ تصل بلا أبوابٍ
      # تُسقط أكثرَ الزوّار على مسارٍ واحد.
      for door in "/owners" "/developers"; do
        grep -q "href=\"$door\"" "$served" \
          || fail "بابُ $door غير معروضٍ من الخادم في الواجهة"
      done
      # **ولا بابَ للمقاولات**: خرجت إلى منصةٍ مستقلة (قرار 21 ديسمبر 2026)،
      # و«قريباً» على بابٍ لن يأتي هنا وعدٌ لا يُوفى. والفحصُ يمنع عودتَه سهواً.
      grep -q 'href="/contracting"' "$served" \
        && fail "بابُ المقاولات عاد إلى الواجهة، وقد خرج من المنصة"
      # وقائمةُ المحافظات تُقرأ من البوّابة، وهي في هذا الفحص غيرُ موصولة
      # بقصد — **فالمُتحقَّقُ منه هيكلُ المُنتقي لا اسمُ محافظةٍ بعينها**.
      # وكان الفحصُ يطلب «الزقازيق» حين كانت القائمةُ مكتوبةً في الواجهة؛
      # وبقاؤه كان سيُلزمنا بمحافظةٍ مكتوبةٍ بيد ليمرّ.
      grep -q 'كلُّ المحافظات' "$served" \
        || fail "مُنتقي المكان غير معروضٍ من الخادم في الواجهة"
      grep -q 'اختر المحافظة أولاً' "$served" \
        || fail "مُنتقي المركز لا يقول لماذا هو مُعطَّل حين لا محافظة" ;;
    *)
      # البوّابةُ غيرُ موجودةٍ في هذا الفحص بقصد، فالمتوقَّعُ حالةُ الانقطاع —
      # **ويُثبَت أنها ليست حالةَ «لا نتائج»**. وخلطُهما يجعل عطباً عابراً يبدو
      # سوقاً خالياً: يحفظ الباحثُ بحثاً لن يُنبَّه عليه، أو ينصرف وهو يظنّ أن
      # لا شيءَ هنا. والصفحتان متشابهتان بالعين، فلا يُمسك الخلطَ إلا فحص.
      grep -q 'تعذّر عرضُ الإعلانات' "$served" \
        || fail "حالةُ انقطاع البوّابة غير معروضةٍ من الخادم في: $route"
      if grep -q 'لا إعلانات معروضة بعد' "$served"; then
        fail "انقطاعُ البوّابة يُعرض «لا نتائج» في: $route"
      fi
      if grep -q 'احفظ هذا البحث' "$served"; then
        fail "انقطاعُ البوّابة يدعو إلى حفظ بحثٍ لن يُنبَّه عليه في: $route"
      fi ;;
  esac

  # ولا اسمَ خدمةٍ داخلية في النسخة التي يقرؤها الإنسان. والفحصُ على **النصّ
  # المرئي** لا على الـ HTML الخام: اسمُ صِنفٍ في CSS أو `data-testid` لا يكشف
  # شيئاً لأحد. و`listings` مسارٌ عامٌّ لصفحة الإعلان، فليست في القائمة.
  visible="$(node scripts/visible-text.mjs "$served")"
  for internal in catalog discovery verification moderation analytics; do
    if printf '%s' "$visible" | grep -qiE -- "$internal"; then
      fail "اسمُ خدمةٍ داخلية ظهر في نصّ الصفحة المرئي ($route): $internal"
    fi
  done

  for pair in "${NEEDLES[@]}"; do
    leak_scan "${pair%%|*}" "${pair##*|}" "$served" "الـ HTML المُسلَّم ($route)"
  done
done

# حمولةُ الـ RSC المُسبَقة وحزمةُ المتصفح: تخصّان الصفحات الساكنة والأصولَ المشتركة.
for pair in "${NEEDLES[@]}"; do
  needle="${pair%%|*}"
  what="${pair##*|}"
  if find .next/server/app -name '*.rsc' -print0 2>/dev/null \
     | xargs -0 -r grep -qlF -- "$needle" 2>/dev/null; then
    fail "$what ظهر في حمولة الـ RSC المُسبَقة"
  fi
  if grep -rqlF -- "$needle" .next/static 2>/dev/null; then
    fail "$what ظهر في حزمة المتصفح"
  fi
done

echo "المُسلَّم من ${#ROUTES[@]} مسارات: عربيٌّ من اليمين لليسار، نصُّه فيه، ولا اسمَ خدمةٍ داخلية، ولا عنوانَ Gateway في HTML ولا RSC ولا حزمة المتصفح."
