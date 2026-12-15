#!/usr/bin/env bash
# فحصٌ على الناتج لا على الإعداد (تذكرة 03).
#
# «يُفهرَس ما يُعرض من الخادم» ليس إعداداً يُقرأ بل حقيقةٌ فيما يصل المتصفح.
# فالفحص **يشغّل البناء ويطلب الصفحة** ثم يؤكد على ما سلّمه الخادم فعلاً — لا على
# ملفٍّ ساكنٍ في `.next`، لأن ذلك الملف لا يُنتَج أصلاً لصفحةٍ تقرأ بيانات
# (`force-dynamic`)، وهي بالضبط صفحةُ القائمة وصفحةُ الإعلان اللتان يعنيهما
# MELK-0029.
#
# ويفحص التسرُّب على **كل ما يصل المتصفح**: الـ HTML المُسلَّم، وحمولةُ الـ RSC،
# وحزمةُ المتصفح — فإدراجُ قيمةٍ في مكوّنِ خادمٍ يضعها في الـ HTML ولا يضعها في
# `.next/static` بحال.
set -euo pipefail

cd "$(dirname "$0")/.."

fail() {
  echo "فشل: $1" >&2
  exit 1
}

[ -d ".next" ] || fail "لا ناتجَ بناء — شغّل: npm run build"
[ -d ".next/static" ] || fail "لا حزمةَ متصفح لفحصها في .next/static"

# قيمةُ عنوان الـ Gateway تُقرأ من الصدفة، وإلا من ملفات البيئة التي يقرؤها Next
# وقتَ البناء — فتشغيلُ المطوّر المكتوب في README يضعها في .env.local لا في
# الصدفة، والفحصُ الذي يتخطّى حينها هو فحصٌ لا يحرس شيئاً.
read_env_value() {
  local key="$1" file
  for file in .env.local .env.production.local .env.production .env; do
    [ -f "$file" ] || continue
    local line
    line="$(grep -m1 -E "^[[:space:]]*${key}=" "$file" || true)"
    if [ -n "$line" ]; then
      printf '%s' "${line#*=}" | sed -e 's/^["'"'"']//' -e 's/["'"'"']$//'
      return 0
    fi
  done
  return 1
}

GATEWAY_VALUE="${GATEWAY_BASE_URL:-}"
if [ -z "$GATEWAY_VALUE" ]; then
  GATEWAY_VALUE="$(read_env_value GATEWAY_BASE_URL || true)"
fi
if [ -z "$GATEWAY_VALUE" ]; then
  fail "GATEWAY_BASE_URL غير مضبوط لا في الصدفة ولا في ملفات البيئة — ولا يصحّ أن يتخطّى فحصُ التسرُّب"
fi

PORT="$(python3 -c 'import socket; s=socket.socket(); s.bind(("127.0.0.1",0)); print(s.getsockname()[1]); s.close()')"
SERVED="$(mktemp -t served-XXXXXX.html)"
SERVER_PID=""

cleanup() {
  [ -n "$SERVER_PID" ] && kill "$SERVER_PID" 2>/dev/null || true
  rm -f "$SERVED"
}
trap cleanup EXIT

GATEWAY_BASE_URL="$GATEWAY_VALUE" npx --no-install next start -p "$PORT" >/tmp/next-start-check.log 2>&1 &
SERVER_PID=$!

for _ in $(seq 1 40); do
  if curl -fsS -o "$SERVED" --max-time 5 "http://127.0.0.1:${PORT}/" 2>/dev/null; then
    break
  fi
  if ! kill -0 "$SERVER_PID" 2>/dev/null; then
    cat /tmp/next-start-check.log >&2
    fail "الخادم توقّف قبل أن يردّ"
  fi
  sleep 0.5
done

[ -s "$SERVED" ] || { cat /tmp/next-start-check.log >&2; fail "الخادم لم يسلّم الصفحة"; }

# ما سلّمه الخادم فعلاً: اللغةُ والاتجاه ونصُّ الصفحة، بلا تشغيل جافاسكربت.
grep -q 'lang="ar"' "$SERVED" || fail 'المُسلَّم لا يحمل lang="ar"'
grep -q 'dir="rtl"' "$SERVED" || fail 'المُسلَّم لا يحمل dir="rtl"'
grep -q 'لا إعلانات معروضة بعد' "$SERVED" || fail "نصُّ الصفحة غير معروضٍ من الخادم"
grep -q 'احفظ هذا البحث' "$SERVED" || fail "مخرجُ حالة «لا نتائج» غير معروضٍ من الخادم"
grep -q 'مِلْك' "$SERVED" || fail "اسمُ المنصة غير معروضٍ من الخادم"

# ولا اسمَ خدمةٍ داخلية في نسخةٍ تُفهرَس. والقائمةُ تقتصر على ما ليس مساراً عامّاً:
# `listings` مسارُ صفحةِ الإعلان العام (تذكرة 04)، و`gateway` يحرسه فحصُ التسرُّب.
for internal in catalog discovery verification moderation analytics; do
  if grep -qi -- "$internal" "$SERVED"; then
    fail "اسمُ خدمةٍ داخلية ظهر في الصفحة المُسلَّمة: $internal"
  fi
done

# التسرُّب: على كل ما يصل المتصفح.
leak_scan() {
  local needle="$1" what="$2"
  if grep -qlF -- "$needle" "$SERVED" 2>/dev/null; then
    fail "$what ظهر في الـ HTML المُسلَّم"
  fi
  if find .next/server/app -name '*.rsc' -print0 2>/dev/null \
     | xargs -0 -r grep -qlF -- "$needle" 2>/dev/null; then
    fail "$what ظهر في حمولة الـ RSC"
  fi
  if grep -rqlF -- "$needle" .next/static 2>/dev/null; then
    fail "$what ظهر في حزمة المتصفح"
  fi
}

leak_scan "$GATEWAY_VALUE" "عنوانُ الـ Gateway"
leak_scan "GATEWAY_BASE_URL" "اسمُ متغيّر عنوان الـ Gateway"

# وقيمةُ أي متغيّرٍ بالبادئة العامة تُستبدَل حرفيّاً في الحزمة، فاسمُه لا يظهر وقيمتُه تظهر.
while IFS= read -r key; do
  [ -n "$key" ] || continue
  value="$(read_env_value "$key" || true)"
  [ -n "$value" ] || continue
  leak_scan "$value" "قيمةُ $key"
done < <(grep -hoE '^[[:space:]]*NEXT_PUBLIC_[A-Z0-9_]+' .env.local .env.production.local .env.production .env 2>/dev/null | tr -d ' ' || true)

echo "المُسلَّم من الخادم: عربيٌّ من اليمين لليسار، نصُّه فيه، ولا عنوانَ Gateway في HTML ولا RSC ولا حزمة المتصفح."
