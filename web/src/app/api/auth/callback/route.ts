import { NextRequest, NextResponse } from "next/server";

import { callbackUrl, webOrigin } from "@/lib/auth";
import { createSession } from "@/lib/api/client";
import { safeNext } from "@/lib/safe-next";
import {
  ID_TOKEN_COOKIE,
  OIDC_COOKIE,
  SESSION_COOKIE,
  sessionCookieOptions,
} from "@/lib/session";

/**
 * العودةُ من Keycloak: يُطابَق `state`، ويُبادَل الرمزُ عبر البوّابة، وتُكتب الجلسة.
 *
 * **و`state` شرطٌ لا زينة**: بغيره يُرسَل إليك رابطُ عودةٍ برمزِ تفويضِ غيرك، فتدخل
 * بحسابه وتظنّه حسابك (CSRF على الدخول، RFC 6749 §10.12).
 */
export async function GET(request: NextRequest) {
  const origin = webOrigin(request.nextUrl.origin);
  const back = (outcome: string) => {
    const url = new URL("/account", origin);
    url.searchParams.set("auth", outcome);
    const response = NextResponse.redirect(url, 303);
    response.cookies.delete({ name: OIDC_COOKIE, path: "/api/auth" });
    return response;
  };

  const params = request.nextUrl.searchParams;
  // ألغى الزائرُ أو رفض Keycloak الطلب: لا رمزَ يُبادَل.
  if (params.get("error")) return back("cancelled");

  let pending: { state?: string; verifier?: string; next?: string } = {};
  try {
    pending = JSON.parse(request.cookies.get(OIDC_COOKIE)?.value ?? "{}");
  } catch {
    pending = {};
  }
  const code = params.get("code");
  if (!code || !pending.state || !pending.verifier || params.get("state") !== pending.state) {
    return back("expired");
  }

  const result = await createSession({
    code,
    codeVerifier: pending.verifier,
    redirectUri: callbackUrl(origin),
  });
  if (!result.ok) return back(result.failure === "rejected" ? "expired" : "unavailable");

  // **ويُفحص `next` ثانيةً هنا**: الكعكةُ كتبناها، لكنّ الفحصَ عند الاستعمال لا يفترض
  // أن ما كُتب لم يتغيّر — وهو سطرٌ واحد.
  const next = safeNext(pending.next) ?? "/account";
  const response = NextResponse.redirect(new URL(next, origin), 303);
  response.cookies.delete({ name: OIDC_COOKIE, path: "/api/auth" });
  response.cookies.set(SESSION_COOKIE, result.accessToken, sessionCookieOptions(result.expiresIn));
  if (result.idToken) {
    // **أطولُ من رمز الوصول بقصد**: الخروجُ يحتاجه بعد أن تنتهي الجلسةُ هنا، لأن
    // جلسةَ Keycloak نفسَها أطول — وبغيره يسأل Keycloak «أتريد الخروج؟».
    response.cookies.set(ID_TOKEN_COOKIE, result.idToken, sessionCookieOptions(60 * 60 * 12));
  }
  return response;
}
