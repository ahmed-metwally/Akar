import { NextRequest, NextResponse } from "next/server";

import {
  authorizeUrl,
  enabledSocialProviders,
  isSocialProvider,
  newState,
  pkce,
  webOrigin,
  type AuthKind,
} from "@/lib/auth";
import { safeNext } from "@/lib/safe-next";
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
  // `?idp=google`: مزوّدٌ من القائمة ومُفعَّلٌ وحدَه — وغيرُه يُهمَل فيُفتح دخولُ Keycloak.
  const asked = request.nextUrl.searchParams.get("idp");
  const idp =
    isSocialProvider(asked) && enabledSocialProviders().includes(asked) ? asked : undefined;
  const response = NextResponse.redirect(
    authorizeUrl(kind, { origin, state, challenge, idp }),
    303,
  );
  // `?next=`: إلى أين يعود بعد الدخول — مسارٌ داخليٌّ وحدَه (تذكرة 281). ويُحفظ مع
  // `state` في الكعكة نفسها، لا في رابط العودة: Keycloak يقبل رابطَ عودةٍ مسجَّلاً واحداً.
  const next = safeNext(request.nextUrl.searchParams.get("next"));
  response.cookies.set(
    OIDC_COOKIE,
    JSON.stringify(next ? { state, verifier, next } : { state, verifier }),
    oidcCookieOptions,
  );
  return response;
}
