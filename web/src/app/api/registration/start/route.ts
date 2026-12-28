import { randomUUID } from "node:crypto";

import { NextRequest, NextResponse } from "next/server";

import { startRegistration } from "@/lib/api/client";
import { PENDING_PHONE_COOKIE } from "@/lib/session";

/**
 * بدءُ التسجيل — الخادمُ وحدَه (تذكرة #252 · #65).
 *
 * **ويستقبل نموذجاً لا JSON**: الصفحةُ تُرسل `<form method="post">` فتعمل بلا
 * جافاسكربت (`check:ssr`)، والردُّ تحويلةُ 303 — فزرُّ الرجوع لا يُعيد إرسالَ
 * الطلب.
 *
 * **وبصمةُ الجهاز كعكةٌ معتِمةٌ من هذا الخادم، لا بصمةُ عتاد.** حدُّ المعدّل
 * «لكل رقم ولكل جهاز» شرطٌ أمنيٌّ (`ARCHITECTURE.md` §8)، ويحتاج معرّفاً ثابتاً
 * لهذا المتصفّح. **وقيمةٌ عشوائيةٌ يضعها الخادمُ تكفيه**: لا تُشتقّ من خصائص
 * الجهاز، فلا تُستعمل تتبُّعاً بين المواقع، **ويمسحها المستخدمُ بمسح كعكاته** —
 * وبصمةُ عتادٍ تفعل عكسَ الثلاثة.
 */
const DEVICE_COOKIE = "melk_device";

export async function POST(request: NextRequest) {
  const form = await request.formData();
  // **والنموذجُ أولاً**: رقمٌ جديدٌ يُكتب يغلب ما بقي من محاولةٍ سابقة.
  const phone =
    String(form.get("phone") ?? "").trim() ||
    (request.cookies.get(PENDING_PHONE_COOKIE)?.value ?? "");

  let device = request.cookies.get(DEVICE_COOKIE)?.value ?? "";
  let fresh = false;
  if (!device) {
    device = randomUUID().replace(/-/g, "");
    fresh = true;
  }

  const result = await startRegistration(phone, device);
  const url = new URL("/register", request.url);
  if (result.ok) {
    url.searchParams.set("step", "code");
    url.searchParams.set("challenge", result.challengeId);
  } else {
    url.searchParams.set("error", result.failure);
    if (phone) url.searchParams.set("phone", phone);
  }

  const response = NextResponse.redirect(url, 303);
  if (result.ok) {
    response.cookies.set(PENDING_PHONE_COOKIE, phone, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: "/api/registration",
      maxAge: result.expiresIn,
    });
  }
  if (fresh) {
    response.cookies.set(DEVICE_COOKIE, device, {
      httpOnly: true,
      sameSite: "lax",
      secure: process.env.NODE_ENV === "production",
      path: "/",
      maxAge: 60 * 60 * 24 * 365,
    });
  }
  return response;
}
