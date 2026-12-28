#!/usr/bin/env bash
# يُشغّل المنصةَ محلياً: الخدماتُ الأربعُ خلف البوّابة، ثم البوّابة.
#
#   ./run-platform.sh        يُشغّل ويبقى — Ctrl+C يُنهي الجميع
#
# **لماذا وُجد**: `dev.sh` يُهيّئ القاعدةَ ويُشغّل الطقم، و`run-service.sh` يُشغّل
# خدمةً واحدة — **ولا أمرَ يُقيم المنصة**. فكان حالُها الافتراضيُّ أن تُفتح بلا
# بيانات: البوّابةُ وحدَها تعمل، فتُجيب `{"detail":"unreachable"}` على كل قراءة،
# **والصفحاتُ تعرض فراغاً لأن `orEmpty` يُحوّل العطبَ إلى «لا نتائج»**.
#
# **والمنافذُ هنا هي نفسُها التي في `.env`**: عنوانٌ يختلف عن منفذٍ يُنتج نفسَ
# الفراغ الصامت، فيُقرأان من مكانٍ واحد.
set -uo pipefail
cd "$(dirname "$0")"

[ -f .env ] || { echo "لا يوجد .env في جذر المستودع"; exit 1; }
set -a; . ./.env; set +a
export PYTHONIOENCODING="${PYTHONIOENCODING:-utf-8}"

# طرفٌ جديدٌ خارج البيئة الافتراضية لا Django فيه — كما في dev.sh.
if [ -z "${VIRTUAL_ENV:-}" ]; then
  for activate in venv/Scripts/activate venv/bin/activate; do
    # shellcheck disable=SC1090
    [ -f "$activate" ] && { . "$activate"; break; }
  done
fi

port_of() {  # المنفذُ من عنوانِ الجار في .env، فلا رقمَ مكرَّرٌ ينجرف
  printf '%s' "${1##*:}"
}
IDENTITY_PORT="$(port_of "${IDENTITY_BASE_URL:-http://127.0.0.1:8001}")"
CATALOG_PORT="$(port_of "${CATALOG_LISTINGS_BASE_URL:-http://127.0.0.1:8002}")"
ANALYTICS_PORT="$(port_of "${ANALYTICS_BASE_URL:-http://127.0.0.1:8005}")"
VERIFICATION_PORT="$(port_of "${VERIFICATION_BASE_URL:-http://127.0.0.1:8102}")"
GATEWAY_PORT="$(port_of "${GATEWAY_BASE_URL:-http://127.0.0.1:8000}")"

for name in IDENTITY_BASE_URL CATALOG_LISTINGS_BASE_URL ANALYTICS_BASE_URL \
            VERIFICATION_BASE_URL; do
  value="${!name:-}"
  case "$value" in
    http://127.0.0.1:*|http://localhost:*) ;;
    *) echo "⚠ $name = ${value:-<غير مضبوط>} — ليس عنواناً محلياً."
       echo "  أسماءُ compose لا تُحلّ على الجهاز، والبوّابةُ تُجيب unreachable." ;;
  esac
done

# **ومنفذٌ مشغولٌ يُقال قبل البدء لا بعده.** خدمةٌ قديمةٌ ما زالت قائمةً على
# المنفذ تُبقي نفسَها **ببيئتها القديمة**: البوّابةُ تُجيب، فيبدو كلُّ شيءٍ
# يعمل، وهي تنادي عنواناً صحّحناه في `.env` منذ دقائق. وما يَظهر حينها أن
# التصحيحَ لم ينفع — **وهو نفَع، لكنّ من يقرؤه لم يُعَد تشغيله**.
busy=""
for pair in "identity:$IDENTITY_PORT" "catalog_listings:$CATALOG_PORT" \
            "analytics:$ANALYTICS_PORT" "verification:$VERIFICATION_PORT" \
            "gateway:$GATEWAY_PORT"; do
  if curl -fsS --max-time 1 "http://127.0.0.1:${pair##*:}/healthz" >/dev/null 2>&1; then
    busy="$busy  · ${pair%%:*} على ${pair##*:}\n"
  fi
done
if [ -n "$busy" ]; then
  printf "⚠ منافذُ مشغولةٌ بخدماتٍ قائمةٍ بالفعل:\n%b" "$busy"
  echo "  وهي تعمل ببيئتها وقتَ تشغيلها، لا بـ.env الآن."
  echo "  أوقِفها أولاً (Ctrl+C في طرفها، أو):"
  echo "      netstat -ano | grep -E ':(8000|8001|8002|8005|8102)\s.*LISTENING'"
  echo "      taskkill //PID <الرقم> //F"
  echo
  read -r -p "  أُكمل على ما بقي من منافذَ حرّة؟ [y/N] " answer
  case "$answer" in [yY]*) ;; *) echo "  تُرك."; exit 1 ;; esac
fi

LOGS=".logs"
mkdir -p "$LOGS"

PIDS=()
stop() { echo; echo "── إيقاف"; for pid in "${PIDS[@]}"; do kill "$pid" 2>/dev/null; done; }
trap stop EXIT INT TERM

start() {  # start <service> <port>
  echo "── $1 على $2"
  ./services/run-service.sh "$1" "$2" >"$LOGS/$1.log" 2>&1 &
  PIDS+=("$!")
}

wait_ready() {  # wait_ready <name> <port>
  for _ in $(seq 1 40); do
    if curl -fsS "http://127.0.0.1:$2/readyz" >/dev/null 2>&1; then
      echo "   جاهز: $1"; return 0
    fi
    sleep 0.5
  done
  echo "   ✗ $1 لم يَجهز — السببُ في $LOGS/$1.log:"
  tail -12 "$LOGS/$1.log" | sed 's/^/     /'
  return 1
}

# **ورفعُ المستند يحتاج نسخةَ سياسةِ احتفاظٍ سارية**، ولا هجرةَ تُدخلها: قاعدةٌ
# أُعيد بناؤها كان يسقط فيها كلُّ رفع. فنسخةُ تطويرٍ تُدخَل إن لم تكن نسخة —
# ونسخةٌ حقيقيةٌ لا تُمَسّ. وفشلُها يُقال ولا يوقف المنصة: القراءةُ لا تحتاجها.
python db/fixtures/dev_retention_policy.py \
  || echo "   ⚠ لم تُضبط سياسةُ الاحتفاظ — رفعُ المستند سيسقط حتى تُضبط."

# **Keycloak وMailpit حاويتان لا خدمتان من التسع** (MELK-0042): يُشغّلهما
# `docker compose up -d`. وغيابُهما لا يوقف المنصة — التصفُّحُ لا يحتاج حساباً —
# لكنه يُقال: الدخولُ والتسجيلُ يسقطان حتى يعودا، والبوّابةُ تردّ 503 على كل طلبٍ
# مُصادَقٍ ومفاتيحُه غيرُ مُخزَّنة.
if ! curl -fsS --max-time 2 "${KEYCLOAK_ISSUER:-http://localhost:8080/realms/melk}/.well-known/openid-configuration" >/dev/null 2>&1; then
  echo "   ⚠ Keycloak لا يُجيب على ${KEYCLOAK_ISSUER:-http://localhost:8080/realms/melk}"
  echo "     الدخولُ والتسجيلُ معطَّلان حتى:   docker compose up -d keycloak mailpit"
fi

start identity "$IDENTITY_PORT"
start catalog_listings "$CATALOG_PORT"
start analytics "$ANALYTICS_PORT"
start verification "$VERIFICATION_PORT"
wait_ready identity "$IDENTITY_PORT"
wait_ready catalog_listings "$CATALOG_PORT"
wait_ready analytics "$ANALYTICS_PORT"
wait_ready verification "$VERIFICATION_PORT"

start gateway "$GATEWAY_PORT"
wait_ready gateway "$GATEWAY_PORT"

echo
echo "═══════════════════════════════════════════════"
# **ولا يُطبع `/api/v1/` وحدَه**: لا مسارَ عليه، ففتحُه يُعطي 404 بقائمةِ
# المسارات — وهو جوابٌ صحيحٌ يُقرأ عطباً. فيُطبع ما يُفتح فعلاً.
echo "البوّابةُ حيّة:   http://127.0.0.1:$GATEWAY_PORT/readyz"
echo "وأولُ قراءةٍ:     http://127.0.0.1:$GATEWAY_PORT/api/v1/areas/shapes?level=1"
echo
echo "  الدخولُ والتسجيل:   ${KEYCLOAK_ISSUER:-http://localhost:8080/realms/melk}"
echo "  بريدُ التطوير:      http://localhost:${MAILPIT_UI_PORT:-8025}   (رابطُ تأكيد البريد هنا)"
echo
echo "  وللويب في طرفٍ آخر:   cd web && npm run dev"
echo "  وGATEWAY_BASE_URL في web/.env.local يجب أن يكون:"
echo "      http://127.0.0.1:$GATEWAY_PORT"
echo
echo "  السجلّات: .logs/<service>.log            و Ctrl+C يُنهي الجميع"
echo "═══════════════════════════════════════════════"
wait
