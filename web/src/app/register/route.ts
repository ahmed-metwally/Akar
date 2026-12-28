import type { NextRequest } from "next/server";

import { startAuth } from "@/lib/auth-start";

/**
 * إنشاءُ حساب: صفحةُ Keycloak بالعربية (MELK-0042) — الاسمُ الرباعيُّ والموبايلُ
 * والبريدُ ونوعُ الحساب. ثم رابطٌ على البريد يؤكّده، وفيه تُضبط كلمةُ المرور.
 * **ولا رمزَ ولا رسالةَ نصّية.**
 */
export function GET(request: NextRequest) {
  return startAuth(request, "register");
}
