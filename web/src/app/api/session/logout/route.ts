import { NextRequest, NextResponse } from "next/server";

import { SESSION_COOKIE } from "@/lib/session";

/**
 * الخروج: تُمسح الكعكةُ ويعود الزائرُ إلى صفحة الحساب.
 *
 * **ونموذجٌ لا رابط**: `POST` وحدَه يُخرج، فرابطٌ في صفحةٍ أخرى أو صورةٌ تُحمَّل
 * لا تُخرج أحداً. **والرمزُ نفسُه يبقى صالحاً حتى ينتهي** (٩٠٠ ثانية) — لا قائمةَ
 * إبطالٍ في البوّابة بعد؛ وذلك من Keycloak (MELK-0042) لا من هنا.
 */
export async function POST(request: NextRequest) {
  const response = NextResponse.redirect(new URL("/account", request.url), 303);
  response.cookies.delete(SESSION_COOKIE);
  return response;
}
