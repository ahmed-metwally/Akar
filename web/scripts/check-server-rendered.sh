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
#
# ═════ ولمَ جولتان لا جولة ═════
#
# كان الفحصُ يُشغَّل على **منفذٍ ميتٍ وحده** ويؤكّد حالةَ الانقطاع. فكان:
#
#   - يمرّ أخضر على انحدارٍ يُرجع `null` دائماً — لا شيءَ يُثبت أن إعلاناً يُعرض،
#   - ويُحمِّر البوابةَ على مكدَّسٍ **سليم**: جُرِّب ببوّابةٍ قائمة فخرج `exit 1`.
#
# فصار يُجري الجولتين: **بوّابةٌ قائمة** (بديلةٌ تُجيب على شكل العقد) تُثبت أن
# الإعلانَ وسعرَه وتاريخَ سعره تخرج من الخادم في الـHTML، و**بوّابةٌ ميتة** تُثبت
# أن الانقطاع يُعرض انقطاعاً لا «لا نتائج».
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
# المشتري والمستأجر عنوانُه. **وصفحةُ الإعلان منها**: هي أولُ ما يُلصق في محادثة،
# وكانت خارج القائمة فلا يُفحص عرضُها من الخادم ولا تسرُّبُها.
FIXTURE_ID="$(node -e 'import("./scripts/stub-gateway.mjs").then(m=>process.stdout.write(m.FIXTURE_LISTING_ID))')"
#
# **وعرضُ الخريطة منها** (`?view=map`): القسمُ الذي اختفى يومَ `89b279e` لم يكن
# في هذه القائمة أصلاً، فلم يكن ليُمسَك هنا بحال. والوضعُ في العنوان قصداً كي
# تُفهرَس الخريطةُ وتُشارَك — فهو مسارٌ يُراد فهرستُه كغيره.
ROUTES=("/" "/listings" "/listings?purpose=rent" "/listings?view=map" "/listings/${FIXTURE_ID}" "/saved" "/about" "/contact" "/intelligence" "/register" "/register?step=code&challenge=11111111-1111-1111-1111-111111111111")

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

# ولا يُسمّى عنوانُ الـ Gateway بالبادئة العامة بحال: ما يحملها يُستبدَل حرفيّاً في
# حزمة المتصفح. والفحصُ على **وجود المفتاح** لا على قيمته — فقيمةُ متغيّرٍ عامٍّ في
# الحزمة سلوكُه المقصود لا تسرُّب.
PUBLIC_GATEWAY_KEYS="$(node scripts/read-env.mjs --keys-matching '^NEXT_PUBLIC_.*GATEWAY')"
if [ -n "$PUBLIC_GATEWAY_KEYS" ]; then
  echo "$PUBLIC_GATEWAY_KEYS" >&2
  fail "عنوانُ الـ Gateway مُسمّىً بالبادئة العامة — ما يحملها يصل المتصفح"
fi

# وسمُ افتراق العقد كما يكتبه `src/lib/contract-guard.ts` في سجلِّ الخادم.
#
# **ولمَ يُقرأ من الملفِّ لا يُكتب هنا؟** نسختان من وسمٍ تعني أن تغييرَه في
# أحدهما يترك الآخرَ يُفتّش عن نصٍّ لا يُكتب — فيمرُّ الفحصُ أخضرَ على افتراقٍ
# معلَن. وهذا بالضبط صنفُ العطب الذي يُفحص هنا، فلا يصحّ أن يقع فيه الفحص.
DRIFT_MARKER="$(sed -n 's/^export const CONTRACT_DRIFT_MARKER = "\([^"]*\)";$/\1/p' \
  src/lib/contract-guard.ts)"
[ -n "$DRIFT_MARKER" ] \
  || fail "لم أجد CONTRACT_DRIFT_MARKER في src/lib/contract-guard.ts — فحصُ الافتراق بلا إبرة"

# **داخل المستودع لا في `/tmp`**: المسارُ اليونكسيُّ يُسلَّم إلى `node`
# ويندوزيٍّ فيسقط — نفسُ عطب `check-client-current.sh`.
WORK="node_modules/.cache/served"
rm -rf "$WORK"; mkdir -p "$WORK"
SERVER_PID=""
STUB_PID=""

cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  [ -n "$STUB_PID" ] && kill "$STUB_PID" 2>/dev/null || true
  rm -rf "$WORK"
}
trap cleanup EXIT

free_port() {
  node -e 'const s=require("node:net").createServer();s.listen(0,"127.0.0.1",()=>{process.stdout.write(String(s.address().port));s.close()})'
}

# البوّابةُ البديلة أولاً: عنوانُها يدخل البناءَ فيكون إبرةَ تسرُّبٍ حقيقية.
STUB_PORT="$(free_port)"
STUB_LOG="${WORK}/stub.log"
STUB_PORT="$STUB_PORT" node scripts/stub-gateway.mjs >"$STUB_LOG" 2>&1 &
STUB_PID=$!
STUB_URL="http://127.0.0.1:${STUB_PORT}"

for _ in $(seq 1 40); do
  curl -fsS -o /dev/null --max-time 2 "${STUB_URL}/api/v1/listings/${FIXTURE_ID}" 2>/dev/null && break
  sleep 0.25
done
curl -fsS -o /dev/null --max-time 2 "${STUB_URL}/api/v1/listings/${FIXTURE_ID}" \
  || { cat "$STUB_LOG" >&2; fail "البوّابةُ البديلة لم تردّ"; }

# ومنفذٌ لا أحدَ عليه: جولةُ الانقطاع.
DEAD_PORT="$(free_port)"
DEAD_URL="http://127.0.0.1:${DEAD_PORT}"

# إبَرُ التسرُّب في موضعٍ واحد: نسختان تعني أن إضافةً لإحداهما تفقد التغطيةَ في
# الأخرى. والعناوينُ الثلاثة: ما في البيئة، والبديلة، والميت.
NEEDLES=(
  "${GATEWAY_VALUE}|عنوانُ الـ Gateway"
  "${STUB_URL}|عنوانُ البوّابة البديلة"
  "${DEAD_URL}|عنوانُ البوّابة الميتة"
  "GATEWAY_BASE_URL|اسمُ متغيّر عنوان الـ Gateway"
)

# البناءُ من داخل الفحص: فحصٌ يقرأ بناءً قديماً يُبارك ما لم يُبنَ. وسجلُّه في
# المجلد المؤقت لا في مسارٍ مشترك ثابت.
BUILD_LOG="${WORK}/build.log"
GATEWAY_BASE_URL="$STUB_URL" npx --no-install next build >"$BUILD_LOG" 2>&1 || {
  tail -30 "$BUILD_LOG" >&2
  fail "البناء سقط"
}

[ -d ".next/static" ] || fail "لا حزمةَ متصفح لفحصها في .next/static"

leak_scan() {
  local needle="$1" what="$2" where="$3" label="$4"
  if grep -qlF -- "$needle" "$where" 2>/dev/null; then
    fail "$what ظهر في $label"
  fi
}

start_server() {
  local base="$1"
  PORT="$(free_port)"
  START_LOG="${WORK}/start.log"
  GATEWAY_BASE_URL="$base" npx --no-install next start -p "$PORT" >"$START_LOG" 2>&1 &
  SERVER_PID=$!

  local ready=0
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
}

stop_server() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  wait "$SERVER_PID" 2>/dev/null || true
  SERVER_PID=""
}

# ── افتراقُ العقد كما يُعلنه الخادمُ عن نفسه ────────────────────────────────
#
# `contract-guard.ts` يرمي في التطوير **ويُسجِّل في الإنتاج**: صفحةٌ ساقطةٌ على
# رابطِ إعلانٍ حيٍّ أغلى من قسمٍ ناقص (MELK-0029 §٢). وهذا الفحصُ يبني بناءً
# إنتاجياً ويُشغّله — فمسارُ الإنتاج هو الذي يجري هنا، والسجلُّ هو الذي يقول.
#
# **وهو شبكةٌ عامةٌ لا إبرةُ حقلٍ بعينه**: كلُّ حقلٍ يُقرأ بالحارس يُمسَك هنا،
# فحقلٌ يُضاف غداً إلى القراءة محروسٌ بلا سطرٍ يُضاف إلى هذا الملفّ.
assert_no_drift() {
  local mode="$1"
  [ -n "${START_LOG:-}" ] && [ -f "$START_LOG" ] || return 0
  if grep -qF -- "$DRIFT_MARKER" "$START_LOG"; then
    grep -F -- "$DRIFT_MARKER" "$START_LOG" >&2
    fail "[$mode] الخادمُ أعلن افتراقَ العقد أثناء العرض — حقلٌ في required لم يصل في الحمولة"
  fi
}

# كلُّ ما يصحّ في الجولتين: اللغةُ والاتجاهُ والاسمُ، ولا اسمَ خدمةٍ داخلية، ولا
# عنوانَ بوّابة.
common_checks() {
  local route="$1" served="$2"

  grep -q 'lang="ar"' "$served" || fail "المسار $route لا يحمل lang=\"ar\""
  grep -q 'dir="rtl"' "$served" || fail "المسار $route لا يحمل dir=\"rtl\""
  grep -q 'مِلْك' "$served" || fail "اسمُ المنصة غير معروضٍ من الخادم في: $route"

  # ولا اسمَ خدمةٍ داخلية في النسخة التي يقرؤها الإنسان. والفحصُ على **النصّ
  # المرئي** لا على الـ HTML الخام: اسمُ صِنفٍ في CSS أو `data-testid` لا يكشف
  # شيئاً لأحد. و`listings` مسارٌ عامٌّ لصفحة الإعلان، فليست في القائمة.
  local visible
  visible="$(node scripts/visible-text.mjs "$served")"
  local internal
  for internal in catalog discovery verification moderation analytics; do
    if printf '%s' "$visible" | grep -qiE -- "$internal"; then
      fail "اسمُ خدمةٍ داخلية ظهر في نصّ الصفحة المرئي ($route): $internal"
    fi
  done

  local pair
  for pair in "${NEEDLES[@]}"; do
    leak_scan "${pair%%|*}" "${pair##*|}" "$served" "الـ HTML المُسلَّم ($route)"
  done
}

serve_routes() {
  local mode="$1" index=0 route served
  for route in "${ROUTES[@]}"; do
    index=$((index + 1))
    served="${WORK}/${mode}-${index}.html"

    curl -fsS -o "$served" --max-time 15 "http://127.0.0.1:${PORT}${route}" \
      || fail "[$mode] الخادم لم يسلّم المسار: $route"
    [ -s "$served" ] || fail "[$mode] المُسلَّم فارغٌ للمسار: $route"

    common_checks "$route" "$served"

    case "$mode:$route" in
      # ── الصفحاتُ الساكنة: نصُّها هو نصُّها في الجولتين ──
      *":/saved")
        grep -q 'بحثي المحفوظ' "$served" || fail "نصُّ صفحة البحث المحفوظ غير معروضٍ من الخادم" ;;
      *":/about")
        grep -q 'عن مِلْك' "$served" || fail "نصُّ صفحة التعريف غير معروضٍ من الخادم" ;;
      *":/contact")
        grep -q 'تواصل معنا' "$served" || fail "نصُّ صفحة التواصل غير معروضٍ من الخادم" ;;
      *":/")
        # **عنوانُ القسم مقسومٌ بوسمٍ**: آخرُ كلمةٍ في `<span>` ذهبيّ، وهو نسَقُ
        # العناوين — فالفحصُ على الشطر الثابت منه.
        #
        # وأقسامُ الرئيسية ثلاثةٌ بقرار مالك المنتج (22 ديسمبر 2026): الأبوابُ،
        # فالخريطةُ، فكيف تعمل المنصة. **والثلاثةُ تُفحص لا واحدٌ منها**: قسمٌ
        # يسقط من التصيير الخادميِّ يسقط صامتاً إن لم يكن محروساً باسمه.
        grep -q 'ادخل من' "$served" || fail "قسمُ الأبواب غير معروضٍ من الخادم"
        grep -q 'كيف تعمل' "$served" || fail "قسمُ «كيف تعمل المنصة» غير معروضٍ من الخادم"
        # والخريطةُ تسقط بقرارٍ حين لا مضلّعاتِ في القاعدة (MELK-0040)، فلا
        # تُفحص هنا: غيابُها حالةٌ صحيحةٌ لا عطب.
        grep -q 'مِلْك' "$served" || fail "اسمُ المنصة غير معروضٍ من الخادم" ;;

      # **اسمُ المركز في جولة البوّابة القائمة وحدَها.** لا موضعَ في الرئيسية
      # يكتب «الزقازيق» بيد: يأتي من بطاقة الإعلان، ومن قائمة المناطق، ومن
      # الذيل — وثلاثتُها من البوّابة. فطلبُه في الجولتين يطلبه من صفحةٍ
      # بوّابتُها ميتة، وهو تأكيدٌ لا يمكن أن يمرّ.
      "live:/")
        grep -q 'الزقازيق' "$served" || fail "أسماءُ المراكز غير معروضةٍ من الخادم" ;;

      # ── الخريطة: القسمُ يُسلَّم من الخادم، ودبوسٌ واحدٌ على الأقلّ ──
      #
      # **والحاجةُ إليه مقيسة**: `toMapView` تُرجع `null` لكلِّ إعلانٍ حين تفترق
      # الحمولةُ عن العقد، و`ResultsMap` تُرجع `null` على قائمةٍ خاوية — فيختفي
      # القسمُ كلُّه من الـHTML بلا خطأٍ في الكونسول ولا سطرٍ في أيِّ فحص.
      #
      # ويُقبَل أحدُ شكلَين، فكلاهما **قسمٌ معروض**: حاويةُ الخريطة حين يُضبَط
      # مصدرُ البلاطات، ورسالةُ «غيرُ مضبوطة» حين لا يُضبَط (وهو حالُ الفحص: لا
      # `TILE_URL` فيه). والمرفوضُ هو **ألّا يُعرض شيء**.
      #
      # و`SECOND` حمولتُها `location: null` قصداً: فالقسمُ يُعرض وفيه دبوسٌ
      # واحدٌ لا دبوسان — **فالصمتُ على الخاوي مُثبَتٌ مع الصياح على الغائب**.
      "live:/listings?view=map")
        grep -q 'خريطةُ نتائج البحث\|الخريطةُ غيرُ مضبوطة' "$served" \
          || fail "قسمُ الخريطة غيرُ معروضٍ من الخادم والبوّابةُ تُجيب بإعلاناتٍ لها مواضع"
        grep -q 'كلُّ دبوسٍ موضعُ عقارٍ معروض' "$served" \
          || fail "شريطُ عرض الخريطة غيرُ معروضٍ من الخادم في: $route" ;;

      # ── بوّابةٌ قائمة: الإعلانُ نفسُه يخرج من الخادم ──
      "live:/listings"|"live:/listings?purpose=rent")
        grep -q 'الزقازيق\|بلبيس' "$served" \
          || fail "لا إعلانَ معروضٌ من الخادم في: $route (والبوّابةُ تُجيب)"
        grep -q 'جنيه' "$served" || fail "سعرُ الإعلان غير معروضٍ من الخادم في: $route"
        if grep -q 'تعذّر عرضُ الإعلانات' "$served"; then
          fail "حالةُ الانقطاع معروضةٌ والبوّابةُ تُجيب في: $route"
        fi
        if grep -q 'لا إعلانات معروضة بعد' "$served"; then
          fail "«لا نتائج» معروضةٌ والبوّابةُ تُجيب بنتائج في: $route"
        fi ;;
      "live:/listings/"*)
        grep -q 'الخصائص' "$served" || fail "خصائصُ الإعلان غير معروضةٍ من الخادم"
        grep -q 'جنيه' "$served" || fail "سعرُ الإعلان غير معروضٍ من الخادم في صفحته"
        # تاريخُ السعر أظهرُ ما تميّزه هذه الصفحة (MELK-0001)، فيُفحص لا يُفترض.
        grep -q 'تاريخُ السعر' "$served" || fail "تاريخُ السعر غير معروضٍ من الخادم"
        grep -q 'og:image' "$served" || fail "صورةُ المعاينة غير معلَنةٍ في صفحة الإعلان" ;;

      # ── بوّابةٌ ميتة: انقطاعٌ لا «لا نتائج»، وصفحةُ إعلانٍ لا 404 ──
      "down:/listings"|"down:/listings?purpose=rent"|"down:/listings?view=map")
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
      "down:/listings/"*)
        # رابطُ إعلانٍ حيٍّ يُجيب 404 أثناء انقطاعٍ عابر يُسقطه الزاحف — وهو
        # الأصلُ الذي لأجله اختير الويب أولاً (MELK-0029 §2). فالمطلوبُ 200
        # وحالةُ انقطاعٍ مفهومة، لا صفحةُ «غير موجود».
        grep -q 'تعذّر عرضُ هذا الإعلان' "$served" \
          || fail "انقطاعُ البوّابة على صفحة الإعلان لا يُعرض انقطاعاً"
        grep -q 'noindex' "$served" || fail "صفحةُ الانقطاع تُفهرَس — ينقصها noindex" ;;
    esac
  done
}

# ── الجولةُ الأولى: بوّابةٌ قائمة ──
start_server "$STUB_URL"
serve_routes live
assert_no_drift live
stop_server

# ── الجولةُ الثانية: بوّابةٌ ميتة ──
start_server "$DEAD_URL"
serve_routes down
assert_no_drift down

# ولا 404 على رابطِ إعلانٍ حيٍّ حين تنقطع البوّابة: الحالةُ نفسُها تُفحص لا نصُّها.
code="$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 \
  "http://127.0.0.1:${PORT}/listings/${FIXTURE_ID}")"
[ "$code" = "200" ] || fail "انقطاعُ البوّابة يُجيب $code على رابط إعلانٍ حيّ — والـ404 يُسقط الصفحة من الفهرسة"

stop_server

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

echo "جولتان على ${#ROUTES[@]} مسارات: بوّابةٌ قائمة فالإعلانُ وسعرُه وتاريخُه وقسمُ خريطته من الخادم، وبوّابةٌ ميتة فانقطاعٌ لا «لا نتائج» ولا 404 — وعربيٌّ من اليمين لليسار، ولا اسمَ خدمةٍ داخلية، ولا افتراقَ عقدٍ في سجلِّ الخادم، ولا عنوانَ Gateway في HTML ولا RSC ولا حزمة المتصفح."
