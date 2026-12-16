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
