import { NextRequest, NextResponse } from "next/server";

import { logoutUrl, webOrigin } from "@/lib/auth";
import { ID_TOKEN_COOKIE, SESSION_COOKIE } from "@/lib/session";

/**
 * الخروج: تُمسح الكعكتان، ثم يُخرَج من جلسة Keycloak نفسِها ويعود إلى صفحة الحساب.
 *
 * **ومن Keycloak لا من هنا وحدَه**: مسحُ الكعكة يترك جلسةَ Keycloak حيّة، فيُدخِل
 * «ادخل» التاليةُ صاحبَ الجهاز بلا كلمة مرور — وعلى جهازٍ مشتركٍ ذلك دخولٌ بحسابِ غيرك.
 *
 * **ونموذجٌ لا رابط**: `POST` وحدَه يُخرج، فصورةٌ تُحمَّل في صفحةٍ أخرى لا تُخرج أحداً.
 */
export async function POST(request: NextRequest) {
  const origin = webOrigin(request.nextUrl.origin);
  const idToken = request.cookies.get(ID_TOKEN_COOKIE)?.value;
  const response = NextResponse.redirect(logoutUrl({ origin, idToken }), 303);
  response.cookies.delete(SESSION_COOKIE);
  response.cookies.delete(ID_TOKEN_COOKIE);
  return response;
}
