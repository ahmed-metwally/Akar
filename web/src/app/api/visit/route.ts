import { NextRequest, NextResponse } from "next/server";

import { createGatewayClient } from "@/lib/api/client";

/**
 * مُعالِجُ قياس الزيارة — الخادمُ وحدَه (MELK-0051).
 *
 * **ولماذا طبقةٌ وسيطةٌ أصلاً**: عنوانُ البوّابة يُقرأ من بيئة الخادم بلا بادئة
 * `NEXT_PUBLIC_`، فلا يُحقَن في حزمة المتصفح — فالمتصفحُ لا يستطيع مناداتها،
 * **وهذا بقصدٍ لا بنقص**. فيُنادي أصلَنا، ويُنادي هذا المُعالِجُ البوّابةَ.
 *
 * **والعنوانُ يُمرَّر لا يُفترض**: البوّابةُ ترى عنوانَ هذا الخادم لا عنوانَ
 * الزائر، فتُمرَّر `x-forwarded-for` كما وصلت. ولا تقرؤها البوّابةُ إلا إن
 * سُمّيت في `TRUSTED_CLIENT_IP_HEADER` عندها — **فالثقةُ قرارُ نشرٍ لا افتراضُ
 * كود**، وبغير ضبطٍ يبقى عنوانُ هذا الخادم: دقةٌ أقلُّ لا تزويرٌ مقبول.
 */
export async function POST(request: NextRequest) {
  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ detail: "جسمٌ غيرُ صالح" }, { status: 400 });
  }

  const forwarded = request.headers.get("x-forwarded-for");
  const { data, error } = await createGatewayClient().POST("/api/v1/visits", {
    body: body as never,
    headers: forwarded ? { "x-forwarded-for": forwarded } : {},
  });

  if (error || !data) {
    // **ولا يُعرَض للزائر عطب**: القياسُ يسقط صامتاً، والصفحةُ لا تتأثر.
    return NextResponse.json({ detail: "تعذّر التسجيل" }, { status: 503 });
  }
  return NextResponse.json(data, { status: 201 });
}
