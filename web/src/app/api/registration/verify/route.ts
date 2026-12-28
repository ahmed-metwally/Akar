import { NextRequest, NextResponse } from "next/server";

import { verifyRegistration } from "@/lib/api/client";
import {
  PENDING_PHONE_COOKIE,
  SESSION_COOKIE,
  sessionCookieOptions,
} from "@/lib/session";

/**
 * إتمامُ التسجيل — الخادمُ وحدَه (تذكرة #252 · #65).
 *
 * **ورمزُ الوصول لا يصل المتصفحَ قطّ**: يُوضَع في كعكةٍ `httpOnly` (`lib/session.ts`).
 */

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
  response.cookies.set(SESSION_COOKIE, result.accessToken, sessionCookieOptions);
  // الرقمُ المنتظِرُ لا يبقى بعد الإتمام: لا رمزَ يُعاد إرسالُه لحسابٍ قائم.
  response.cookies.set(PENDING_PHONE_COOKIE, "", { path: "/api/registration", maxAge: 0 });
  return response;
}
