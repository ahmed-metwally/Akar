// **الطريقُ الوحيد إلى الخادم.** ولا وحدةَ أخرى في هذا التطبيق تفتح اتصالاً
// شبكياً — يحرسه `scripts/check-gateway-is-the-only-surface.mjs`.
//
// وأنواعُه مولَّدةٌ من `contracts/openapi.yaml` لا مكتوبةٌ بيد
// (`schema.d.ts`): مسارٌ غيرُ موجودٍ في العقد لا يُصرَّف أصلاً، فلا يصل
// المستخدمَ نداءٌ على مسارٍ حُذف أو تغيّر اسمُه.
import "server-only";

import createClient from "openapi-fetch";

import type { paths } from "./schema";

// البوابةُ هي السطحُ الوحيد (MELK-0029 · ADR 0014): لا عنوانَ لخدمةٍ خلفها
// في هذا الملف ولا في غيره. والقراءةُ من بيئة الخادم، فلا يصل المتصفحَ شيء.
function baseUrl(): string {
  const url = process.env.GATEWAY_BASE_URL;
  if (!url) {
    throw new Error(
      "GATEWAY_BASE_URL غير معرَّف — عنوانُ البوابة شرطُ تشغيلٍ لا افتراضٌ صامت",
    );
  }
  if (!/^https?:\/\//.test(url)) {
    throw new Error(`GATEWAY_BASE_URL بلا مخطَّط: ${url}`);
  }
  return url;
}

export function gateway(sessionToken?: string) {
  return createClient<paths>({
    baseUrl: baseUrl(),
    headers: sessionToken
      ? { Authorization: `Bearer ${sessionToken}` }
      : undefined,
  });
}

/** الحسابُ خلف الجلسة. يُنادى من الخادم وحده. */
export async function currentAccount(sessionToken: string) {
  const { data, error, response } = await gateway(sessionToken).GET(
    "/api/v1/me",
  );
  if (error !== undefined || data === undefined) {
    // لا تُمرَّر رسالةُ الخادم كما هي إلى الصفحة: الحالةُ تكفي، والنصُّ قد
    // يحمل تفصيلاً لم يُقصد عرضُه.
    throw new Error(`البوابة أجابت ${response.status}`);
  }
  return data;
}
