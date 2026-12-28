import { NextRequest, NextResponse } from "next/server";

import { authorizeUrl, newState, pkce, webOrigin, type AuthKind } from "@/lib/auth";
import { OIDC_COOKIE, oidcCookieOptions } from "@/lib/session";

/**
 * يبدأ الدخولَ أو التسجيل: حالةٌ وPKCE في كعكة، ثم إلى صفحة Keycloak.
 *
 * **في مكتبةٍ لا في `route.ts`**: Next يرفض صادراتٍ إضافيةً من ملفات المسارات،
 * والمساران (`/login` و`/register`) يتشاركانه.
 */
export function startAuth(request: NextRequest, kind: AuthKind) {
  const origin = webOrigin(request.nextUrl.origin);
  const state = newState();
  const { verifier, challenge } = pkce();
  const response = NextResponse.redirect(
    authorizeUrl(kind, { origin, state, challenge }),
    303,
  );
  response.cookies.set(OIDC_COOKIE, JSON.stringify({ state, verifier }), oidcCookieOptions);
  return response;
}
