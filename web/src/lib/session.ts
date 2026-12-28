/**
 * كعكاتُ الجلسة — مكانٌ واحدٌ لأسمائها وخصائصها.
 *
 * **ورمزُ الوصول لا يصل سكربتاً في الصفحة**: الكعكاتُ `httpOnly`. والرمزُ رمزُ
 * Keycloak (MELK-0042)، وعمرُ الكعكة عمرُه كما أعلنه (`expires_in`) لا رقمٌ هنا.
 */
export const SESSION_COOKIE = "melk_session";

/**
 * رمزُ الهوية — **للخروج وحدَه** (`id_token_hint`): يُخرج من جلسة Keycloak بلا
 * صفحةِ «أتريد الخروج؟». والبوّابةُ لا تقبله مفتاحاً.
 */
export const ID_TOKEN_COOKIE = "melk_id";

/**
 * حالةُ الدخول الجاري: `state` وPKCE `code_verifier`. **عمرُها عشرُ دقائق ومسارُها
 * `/api/auth`**: لا يحملها طلبٌ غيرُ العودة من Keycloak، وتُمسح عندها.
 */
export const OIDC_COOKIE = "melk_oidc";
export const OIDC_MAX_AGE = 600;

const base = {
  httpOnly: true,
  sameSite: "lax" as const,
  secure: process.env.NODE_ENV === "production",
};

export function sessionCookieOptions(maxAge: number) {
  return { ...base, path: "/", maxAge };
}

export const oidcCookieOptions = { ...base, path: "/api/auth", maxAge: OIDC_MAX_AGE };
