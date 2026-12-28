import { createHash, randomBytes } from "node:crypto";

/**
 * الدخولُ والتسجيلُ بـKeycloak (MELK-0042) — عناوينُ صفحاته، وPKCE.
 *
 * **والعنوانُ من بيئة الخادم لا من الكود** (`check:gateway`): `KEYCLOAK_ISSUER`.
 * وهو عنوانٌ يزوره المتصفحُ بنفسه — صفحةُ دخول — لا نداءٌ من الخادم: النداءُ الوحيد
 * (تبادلُ الرمز) يمرّ بالبوّابة.
 */
export class AuthMisconfigured extends Error {}

type Env = { readonly [key: string]: string | undefined };

export function issuer(env: Env = process.env): string {
  const value = (env.KEYCLOAK_ISSUER ?? "").replace(/\/+$/, "");
  if (!/^https?:\/\//.test(value)) {
    throw new AuthMisconfigured("KEYCLOAK_ISSUER must be set to the realm URL");
  }
  return value;
}

/**
 * أصلُ الويب كما سُجِّل في عميل Keycloak. **من البيئة أولاً**: `redirect_uri` يُطابَق
 * حرفاً، فزائرٌ على `127.0.0.1` بدل `localhost` يُردّ بـ«عنوانُ عودةٍ غيرُ صالح».
 */
export function webOrigin(requestOrigin: string, env: Env = process.env): string {
  return (env.WEB_ORIGIN ?? "").replace(/\/+$/, "") || requestOrigin;
}

export function callbackUrl(origin: string): string {
  return `${origin}/api/auth/callback`;
}

const b64url = (bytes: Buffer) => bytes.toString("base64url");

/** RFC 7636: مُتحقِّقٌ عشوائيٌّ وتحدٍّ هو بصمتُه. */
export function pkce() {
  const verifier = b64url(randomBytes(32));
  const challenge = b64url(createHash("sha256").update(verifier).digest());
  return { verifier, challenge };
}

export function newState(): string {
  return b64url(randomBytes(16));
}

export type AuthKind = "login" | "register";

/**
 * الدخولُ بحسابٍ خارجيّ (Google): قائمةٌ مغلقةٌ هنا، والمُفعَّلُ منها من بيئة
 * الخادم (`SOCIAL_PROVIDERS`) — فلا زرَّ لمزوّدٍ لم تُضبط مفاتيحُه في Keycloak فيسقط
 * عند النقر. وتُضبط بـ`infra/keycloak/identity_providers.py`.
 */
export const SOCIAL_PROVIDERS = ["google"] as const;
export type SocialProvider = (typeof SOCIAL_PROVIDERS)[number];

export function enabledSocialProviders(env: Env = process.env): SocialProvider[] {
  const wanted = (env.SOCIAL_PROVIDERS ?? "").split(",").map((s) => s.trim());
  return SOCIAL_PROVIDERS.filter((p) => wanted.includes(p));
}

export function isSocialProvider(value: string | null | undefined): value is SocialProvider {
  return (SOCIAL_PROVIDERS as readonly string[]).includes(value ?? "");
}

/** صفحةُ الدخول أو التسجيل في Keycloak — بالعربية، وتعود إلى `callback`. */
export function authorizeUrl(
  kind: AuthKind,
  opts: { origin: string; state: string; challenge: string; idp?: SocialProvider; env?: Env },
): string {
  const endpoint = kind === "register" ? "registrations" : "auth";
  const params = new URLSearchParams({
    client_id: opts.env?.KEYCLOAK_CLIENT_ID ?? process.env.KEYCLOAK_CLIENT_ID ?? "melk-web",
    response_type: "code",
    scope: "openid",
    redirect_uri: callbackUrl(opts.origin),
    state: opts.state,
    code_challenge: opts.challenge,
    code_challenge_method: "S256",
    ui_locales: "ar",
  });
  // **مباشرةً إلى Google** بلا المرور بصفحة Keycloak: الزائرُ اختار من قبل.
  if (opts.idp) params.set("kc_idp_hint", opts.idp);
  return `${issuer(opts.env)}/protocol/openid-connect/${endpoint}?${params}`;
}

/** الخروجُ من جلسة Keycloak، والعودةُ إلى صفحة الحساب. */
export function logoutUrl(opts: { origin: string; idToken?: string; env?: Env }): string {
  const params = new URLSearchParams({ post_logout_redirect_uri: `${opts.origin}/account` });
  if (opts.idToken) params.set("id_token_hint", opts.idToken);
  else params.set("client_id", opts.env?.KEYCLOAK_CLIENT_ID ?? process.env.KEYCLOAK_CLIENT_ID ?? "melk-web");
  return `${issuer(opts.env)}/protocol/openid-connect/logout?${params}`;
}
