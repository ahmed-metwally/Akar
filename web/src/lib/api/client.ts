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
  return createClient<paths>({ baseUrl: gatewayBaseUrl(), fetch: withLength });
}

/**
 * **الجسمُ نصٌّ بطولٍ معلن، لا تدفُّقٌ مقطَّع.** `openapi-fetch` يبني `Request`
 * جسمُه تدفّق، و`fetch` المرقَّعُ في خادم Next يُرسله `Transfer-Encoding:
 * chunked` بلا `Content-Length` — وخادمُ Django التطويريُّ (WSGI) يقرأ ذلك جسماً
 * فارغاً، فيرجع التسجيلُ 400 «الحقلُ مطلوب» على رقمٍ صحيح. وقِيس هذا على خادم
 * صدى: نفسُ النداء من Node العاري يحمل الطول، ومن داخل Next لا يحمله.
 */
async function withLength(request: Request): Promise<Response> {
  if (request.body === null) return fetch(request);
  return fetch(request.url, {
    method: request.method,
    headers: request.headers,
    // **بايتاتٌ لا نصّ**: مستندُ المالك صورةٌ أو PDF، و`text()` يفكّه UTF-8
    // فيستبدل كلَّ بايتٍ لا يصحّ فيه — فيصل الملفُّ تالفاً بطولٍ صحيح.
    body: await request.arrayBuffer(),
    signal: request.signal,
  });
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

// ═════════════ الحساب (صفحةُ `/account`) ═════════════
//
// **والرمزُ يأتي من كعكةٍ `httpOnly` يقرؤها الخادم** (`lib/session.ts`)، ويُمرَّر
// هنا ترويسةً — فلا يمرّ بالمتصفح ولا يُكتب في الصفحة.

export type AccountType = "owner" | "developer";

export type Account = {
  accountId: string;
  displayName: string;
  name: { given: string; father: string; grandfather: string; family: string };
  accountType: AccountType;
};

/** `signed_out`: لا رمزَ صالح — انتهى أو زُوِّر · `blocked` · `unavailable`. */
export type AccountResult =
  | { ok: true; account: Account }
  | { ok: false; failure: "signed_out" | "blocked" | "unavailable" };

function bearer(token: string) {
  return { Authorization: `Bearer ${token}` };
}

export async function getCurrentAccount(token: string): Promise<AccountResult> {
  try {
    const { data, response } = await createGatewayClient().GET("/api/v1/me", {
      headers: bearer(token),
    });
    if (data) {
      return {
        ok: true,
        account: {
          accountId: data.account_id,
          displayName: data.display_name,
          name: data.name,
          accountType: data.account_type,
        },
      };
    }
    if (response?.status === 401) return { ok: false, failure: "signed_out" };
    if (response?.status === 403) return { ok: false, failure: "blocked" };
    return { ok: false, failure: "unavailable" };
  } catch {
    // بوّابةٌ لا تُجيب أصلاً: الصفحةُ تقول ذلك ولا تسقط.
    return { ok: false, failure: "unavailable" };
  }
}

export type DocumentKind = "ownership_proof" | "national_id_front" | "national_id_back";

/** رموزٌ مُعدَّدة تُصيِّرها الصفحةُ بنصّها — لا نصَّ من الشبكة في الصفحة. */
export type UploadFailure =
  | "signed_out"
  | "too_large"
  | "bad_type"
  | "empty"
  | "unavailable";

export type UploadResult =
  | { ok: true; documentId: string; kind: string }
  | { ok: false; failure: UploadFailure };

/**
 * يرفع مستندَ إثباتٍ لصاحب الجلسة. **والمالكُ من الرمز لا من النموذج**
 * (تذكرة #244): لا حقلَ `owner_id` يُرسَل، فلا يُرفع مستندٌ باسم غيره.
 */
export async function uploadEvidenceDocument(
  token: string,
  kind: DocumentKind,
  file: Blob,
  fileName: string,
): Promise<UploadResult> {
  try {
    const { data, response } = await createGatewayClient().POST(
      "/api/v1/evidence/documents",
      {
        headers: bearer(token),
        // العقدُ يصف `file` نصّاً ثنائياً؛ والجسمُ الحقيقيُّ `FormData` يُبنى هنا.
        body: { kind, file: "" },
        bodySerializer: () => {
          const form = new FormData();
          form.set("kind", kind);
          form.set("file", file, fileName);
          return form;
        },
      },
    );
    if (data) return { ok: true, documentId: data.document_id, kind: data.kind };
    switch (response?.status) {
      case 401:
        return { ok: false, failure: "signed_out" };
      case 413:
        return { ok: false, failure: "too_large" };
      case 415:
        return { ok: false, failure: "bad_type" };
      // **و400 ليست «لم يصل ملف»**: الملفُّ الفارغ يُرَدّ في المُعالِج قبل الشبكة،
      // فـ400 من البوّابة رفضُ جارةٍ خلفها — وقد كانت فعلاً سياسةَ احتفاظٍ غيرَ
      // مُدخَلة. ونصٌّ يلوم المستخدمَ على عطبٍ عندنا يجعله يعيد بلا نهاية.
      default:
        return { ok: false, failure: "unavailable" };
    }
  } catch {
    return { ok: false, failure: "unavailable" };
  }
}
