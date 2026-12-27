import createClient from "openapi-fetch";
import type { paths } from "./schema";

// الـ Gateway هو السطحُ الوحيد (MELK-0029 · MELK-0014): لا ينادي هذا التطبيق
// خدمةً خلفه بحال، وعددُ الخدمات وحدودُها ليست جزءاً من العقد.
//
// والعميلُ مولَّدٌ من `contracts/openapi.yaml` لا مكتوبٌ بيد: الأنواع في
// `schema.d.ts` ناتجٌ يُعاد توليده، ويحرسه `scripts/check-client-current.sh`.
//
// ولا سرَّ في العميل: عنوانُ الـ Gateway يُقرأ من بيئة الخادم بلا بادئة
// `NEXT_PUBLIC_`، فلا يُحقَن في حزمة المتصفح. والحارسُ أدناه يجعل الخرقَ خطأً
// صريحاً وقت التشغيل بدل تسرُّبٍ صامت.
export class GatewayClientMisuse extends Error {}

/** ما يحتاجه هذا الحدُّ من البيئة، لا البيئةَ كلَّها. */
export type GatewayEnv = { readonly [key: string]: string | undefined };

export function gatewayBaseUrl(env: GatewayEnv = process.env): string {
  const base = env.GATEWAY_BASE_URL;
  if (!base) {
    throw new GatewayClientMisuse(
      "GATEWAY_BASE_URL غير مضبوط — عنوانُ الـ Gateway يُقرأ من بيئة الخادم.",
    );
  }
  return base;
}

export function createGatewayClient() {
  if (typeof window !== "undefined") {
    throw new GatewayClientMisuse(
      "عميلُ الـ Gateway للخادم وحده — لا يُستورَد في مكوّنٍ يعمل في المتصفح.",
    );
  }
  return createClient<paths>({ baseUrl: gatewayBaseUrl() });
}

// ═════════════ قياسُ الزيارة (MELK-0051) ═════════════
//
// **ولماذا هنا لا في `lib/analytics.ts`**: `check-single-gateway.sh` يمنع أيَّ
// نداءٍ شبكيٍّ خارج هذا الملف، **والقاعدةُ تُطاع لا تُضيَّق لأجل حالة**. فموضعُ
// كلِّ نداءٍ من هذا التطبيق واحدٌ يُقرأ في مكانٍ واحد — وهذا هو عينُ ما وُضع له.
//
// **والنداءُ إلى أصلِنا نحن لا إلى البوّابة.** عنوانُ البوّابة لا يُحقَن في حزمة
// المتصفح بقصد (أعلاه)، فالمتصفحُ ينادي `/api/visit` — مسارٌ نسبيٌّ على نفس
// الأصل — ومُعالِجُه على الخادم هو من ينادي البوّابة بالعميل المولَّد.

export type VisitEventBody = Record<string, unknown>;
export type VisitAck = {
  visitor_id: string;
  visit_id: string;
  session_gap_minutes: number;
};

/** يُرسل حدثَ تصفُّحٍ من المتصفح إلى مُعالِجنا، ويُرجع ما يُحفَظ للتالي. */
export async function postVisitEvent(body: VisitEventBody): Promise<VisitAck | null> {
  try {
    const response = await fetch("/api/visit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
      // **ولا يُبقي الصفحةَ منتظرةً**: القياسُ يسقط ولا تسقط الصفحة.
      keepalive: true,
    });
    if (!response.ok) return null;
    return (await response.json()) as VisitAck;
  } catch {
    // شبكةٌ ساقطةٌ أو مانعُ إعلاناتٍ يحجب المسار: **لا شيءَ يُعرَض للزائر**.
    return null;
  }
}
