import { NextRequest, NextResponse } from "next/server";

import { verifyRegistration } from "@/lib/api/client";

/**
 * إتمامُ التسجيل — الخادمُ وحدَه (تذكرة #252 · #65).
 *
 * **ورمزُ الوصول لا يصل المتصفحَ قطّ**: يُوضَع في كعكةٍ `httpOnly`، فلا يقرؤه
 * سكربتٌ في الصفحة. **و`localStorage` كان سيُسرِّبه بأولِ ثغرةِ حقنٍ في أيِّ
 * مكوّن** — وهي ثغرةٌ واحدةٌ تكفي لانتحال كلِّ من سجّل.
 *
 * **وهذا أقلُّ ما يُغلق الفجوة لا تصميمُ جلساتٍ نهائي**: MELK-0042 يُحيل
 * الجلساتِ إلى Keycloak (#195–#200)، فتُستبدل هذه الكعكةُ كلُّها.
 */
const SESSION_COOKIE = "melk_session";

/** يُطابق عمرَ الرمز الافتراضيَّ في `_shared/session_token.py` (٩٠٠ ثانية). */
const SESSION_MAX_AGE = 900;

const TYPES = new Set(["owner", "developer"]);

export async function POST(request: NextRequest) {
  const form = await request.formData();
  const read = (key: string) => String(form.get(key) ?? "").trim();

  const challengeId = read("challenge_id");
  const accountType = read("account_type");
  const back = new URL("/register", request.url);
  back.searchParams.set("step", "code");
  if (challengeId) back.searchParams.set("challenge", challengeId);

  // **ونوعٌ ثالثٌ يُرَدُّ هنا لا يُمرَّر**: القيمتان اثنتان، وما عداهما إمّا
  // شاشةٌ قديمةٌ أو طلبٌ مصنوع.
  if (!TYPES.has(accountType)) {
    back.searchParams.set("error", "invalid_code");
    return NextResponse.redirect(back, 303);
  }

  const result = await verifyRegistration({
    challengeId,
    code: read("code"),
    givenName: read("given_name"),
    fatherName: read("father_name"),
    grandfatherName: read("grandfather_name"),
    familyName: read("family_name"),
    accountType: accountType as "owner" | "developer",
  });

  if (!result.ok) {
    back.searchParams.set("error", result.failure);
    return NextResponse.redirect(back, 303);
  }

  const response = NextResponse.redirect(new URL("/account", request.url), 303);
  response.cookies.set(SESSION_COOKIE, result.accessToken, {
    httpOnly: true,
    sameSite: "lax",
    secure: process.env.NODE_ENV === "production",
    path: "/",
    maxAge: SESSION_MAX_AGE,
  });
  return response;
}
