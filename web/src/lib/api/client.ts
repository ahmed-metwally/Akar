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

// ═════════════ التسجيل (تذكرة #252 · #65) ═════════════
//
// **نداءا خادمٍ لا متصفّح**: الصفحةُ تُرسل نموذجاً إلى مُعالِجٍ على أصلِنا،
// والمُعالِجُ ينادي البوّابةَ بالعميل المولَّد. فالرمزُ لا يمرّ بالمتصفح، ولا
// يُحقَن عنوانُ البوّابة في حزمته.
//
// **ولا يُعاد نصُّ الجارة إلى الصفحة**: الحالةُ تُترجَم إلى رمزٍ مُعدَّد
// (`RegistrationFailure`) تُصيِّره الشاشةُ بنصِّها. ونصٌّ يأتي من الشبكة ويُكتب
// في الصفحة بابُ حقنٍ، **والتفريقُ الذي تطلبه التذكرة يبقى**: حدُّ الرقم غيرُ
// حدِّ الجهاز، وتعطُّلُ المزوّد غيرُ الرمزِ الخاطئ.

export type RegistrationFailure =
  | "bad_phone"
  | "rate_phone"
  | "rate_device"
  | "provider_down"
  | "invalid_code"
  | "unavailable";

export type StartResult =
  | { ok: true; challengeId: string; expiresIn: number }
  | { ok: false; failure: RegistrationFailure };

export type VerifyResult =
  | { ok: true; accountId: string; accessToken: string; created: boolean }
  | { ok: false; failure: RegistrationFailure };

/** ما تُرجعه البوّابةُ عند الرفض: `detail` دائماً، و`scope`/`reason` بحسبها. */
type Problem = { detail?: string; scope?: string; reason?: string };

/**
 * بايتاتُ صورةِ إعلانٍ ونوعُها، أو `null` حين لا صورةَ بهذا المعرّف.
 *
 * **ولمَ لا يطلبها المتصفحُ من البوّابة مباشرةً؟** `GATEWAY_BASE_URL` بلا
 * بادئة `NEXT_PUBLIC_` **عمداً**: عنوانُ البوّابة لا يصل حزمةَ المتصفح ولا
 * HTML ولا RSC — و`check-server-rendered.sh` يفحص ذلك في كلِّ جولة. فالصورةُ
 * تمرّ بمسارٍ في الويب كما مرّ التسجيل.
 *
 * **و`openapi-fetch` لا يُستعمل هنا**: هو يُحلِّل JSON، والجسمُ هنا بايتات.
 * فالنداءُ بـ`fetch` مكشوفاً — داخل هذا الملف وحدَه، حيث يسمح حارسُ البوّابة
 * الواحدة.
 */
/**
 * رقمُ واتساب للإعلان، أو `null` حين لم يأذن المالكُ أو لا إعلانَ بهذا
 * المعرّف — **ولا يُفرَّق الحالان** (MELK-0008: الفرقُ نفسُه معلومة).
 */
/**
 * كشفُ واتساب من المتصفح — **داخل حدِّ العميل** حيث يُسمح بالنداء الشبكيّ.
 *
 * ولا يكلّم البوّابةَ مباشرةً: يكلّم مسارَ الويب الذي يحمل كعكةَ الجلسة
 * `httpOnly` عنه، فالرمزُ لا يصل حزمةَ المتصفح.
 */
export type Reveal =
  | { ok: true; url: string }
  | { ok: false; reason: "unauthenticated" | "unavailable" };

/** مقصدٌ يفتحه إنسان، لا مقصدُ نداءٍ من العميل إلى خادمه. */
const WHATSAPP = "https://wa.me/";

export async function revealWhatsApp(listingId: string): Promise<Reveal> {
  const response = await fetch(
    `/api/listings/${encodeURIComponent(listingId)}/contact`,
  );
  if (response.status === 401) return { ok: false, reason: "unauthenticated" };
  if (!response.ok) return { ok: false, reason: "unavailable" };
  const data = (await response.json()) as { phone?: string };
  // **الأرقامُ وحدها**: `wa.me` يرفض المسافاتِ والشرطات، و«+» تُكتب فيه ضمناً.
  const digits = (data.phone ?? "").replace(/\D/g, "");
  if (!digits) return { ok: false, reason: "unavailable" };
  return { ok: true, url: `${WHATSAPP}${digits}` };
}

export async function fetchListingContact(
  listingId: string,
  token: string,
): Promise<{ phone: string } | null> {
  const { data } = await createGatewayClient().GET(
    "/api/v1/listings/{listing_id}/contact",
    {
      params: { path: { listing_id: listingId } },
      headers: { Authorization: `Bearer ${token}` },
    },
  );
  return data ? { phone: data.phone } : null;
}

export async function fetchListingPhoto(
  listingId: string,
  photoId: string,
): Promise<{ contentType: string; body: ArrayBuffer } | null> {
  const response = await fetch(
    `${gatewayBaseUrl()}/api/v1/listings/${encodeURIComponent(listingId)}` +
      `/photos/${encodeURIComponent(photoId)}`,
    { cache: "no-store" },
  );
  if (!response.ok) return null;
  const contentType = response.headers.get("content-type") ?? "";
  // **والنوعُ يُقصر هنا أيضاً.** البوّابةُ تقصره، وهذا الطرفُ يقصره ثانيةً:
  // الطبقتان تحرسان شيئين مختلفين — تلك تحرس ما يخرج من الخدمة، وهذه تحرس ما
  // يُخدَم من **أصل الموقع**، حيث `text/html` يصير صفحةً تعمل.
  if (!/^image\/(jpeg|png|webp)\b/.test(contentType)) return null;
  return { contentType, body: await response.arrayBuffer() };
}

export async function startRegistration(
  phone: string,
  deviceHash: string,
): Promise<StartResult> {
  const { data, error, response } = await createGatewayClient().POST(
    "/api/v1/registration/start",
    { body: { phone, device_hash: deviceHash } },
  );
  if (data) {
    return { ok: true, challengeId: data.challenge_id, expiresIn: data.expires_in };
  }
  const problem = (error ?? {}) as Problem;
  if (response?.status === 429) {
    // **و`scope` هو الفرق**: «جرّب بعد قليل» على الرقم غيرُها على الجهاز —
    // والثانيةُ تعني أن الجهازَ نفسَه بلغ الحدَّ بأرقامٍ عدة.
    return { ok: false, failure: problem.scope === "device" ? "rate_device" : "rate_phone" };
  }
  if (response?.status === 503) return { ok: false, failure: "provider_down" };
  if (response?.status === 400) return { ok: false, failure: "bad_phone" };
  return { ok: false, failure: "unavailable" };
}

export type VerifyInput = {
  challengeId: string;
  code: string;
  givenName: string;
  fatherName: string;
  grandfatherName: string;
  familyName: string;
  accountType: "owner" | "developer";
};

export async function verifyRegistration(input: VerifyInput): Promise<VerifyResult> {
  const { data, response } = await createGatewayClient().POST(
    "/api/v1/registration/verify",
    {
      body: {
        challenge_id: input.challengeId,
        code: input.code,
        given_name: input.givenName,
        father_name: input.fatherName,
        grandfather_name: input.grandfatherName,
        family_name: input.familyName,
        account_type: input.accountType,
      },
    },
  );
  if (data) {
    return {
      ok: true,
      accountId: data.account_id,
      accessToken: data.access_token,
      created: data.created,
    };
  }
  // **ورمزٌ خاطئٌ ومنتهٍ ومُستهلَكٌ واحد**: الجارةُ لا تُفرّقها بقصد، فلا
  // تُفرَّق هنا — وتفريقُها يقول للمحاوِل أيَّ طرفٍ أصاب.
  if (response?.status === 400) return { ok: false, failure: "invalid_code" };
  return { ok: false, failure: "unavailable" };
}
