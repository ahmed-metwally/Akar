import { NextResponse, type NextRequest } from "next/server";
import { LOCALE_HEADER } from "@/lib/i18n/locale";

/**
 * **النسخةُ الإنجليزيةُ تحت `/en` بلا نسخٍ للصفحات** (MELK-0058).
 *
 * `/en/map` يُعاد كتابتُه إلى `/map` نفسِها، ومعه ترويسةٌ تقول «إنجليزي»؛ فالصفحةُ
 * واحدةٌ واللغةُ تُقرأ من الترويسة. والعربيةُ في مكانها بلا بادئة.
 *
 * **والترويسةُ تُكتب في كلِّ طلب، لا تُترك لما جاء به المتصفّح**: من أرسل
 * `x-melk-locale: en` على مسارٍ عربيٍّ لا يقلب لغتَه بذلك.
 */
export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;
  const english = pathname === "/en" || pathname.startsWith("/en/");
  const headers = new Headers(request.headers);
  headers.set(LOCALE_HEADER, english ? "en" : "ar");

  if (!english) return NextResponse.next({ request: { headers } });

  const url = request.nextUrl.clone();
  url.pathname = pathname.slice(3) || "/";
  return NextResponse.rewrite(url, { request: { headers } });
}

export const config = {
  // لا يمرّ على ملفّات Next ولا على الصور والخطوط ولا على مسارات الواجهة الخلفية.
  matcher: ["/((?!_next/|api/|favicon|.*\\.[a-z0-9]+$).*)"],
};
