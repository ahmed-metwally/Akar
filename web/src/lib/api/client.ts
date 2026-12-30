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

/** الوسيلتان خارج المنصة (MELK-0056 ⑦): واتساب أو مكالمة — والرقمُ واحد. */
export type ContactChannel = "whatsapp" | "call";

export async function revealContact(
  listingId: string,
  channel: ContactChannel,
): Promise<Reveal> {
  const response = await fetch(
    `/api/listings/${encodeURIComponent(listingId)}/contact`,
  );
  if (response.status === 401) return { ok: false, reason: "unauthenticated" };
  if (!response.ok) return { ok: false, reason: "unavailable" };
  const data = (await response.json()) as { phone?: string };
  // **الأرقامُ وحدها**: `wa.me` يرفض المسافاتِ والشرطات، و«+» تُكتب فيه ضمناً.
  const digits = (data.phone ?? "").replace(/\D/g, "");
  if (!digits) return { ok: false, reason: "unavailable" };
  return {
    ok: true,
    url: channel === "call" ? `tel:+${digits}` : `${WHATSAPP}${digits}`,
  };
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

// ═════════════ الجلسة: رمزُ تفويضٍ من Keycloak ← رمزُ وصول (MELK-0042) ═════════════
//
// **التسجيلُ والدخولُ صفحاتُ Keycloak** — لا نموذجَ هنا ولا رمزَ لمرة. يعود المتصفحُ
// إلى `/api/auth/callback` برمز تفويض، والمُعالِجُ يُبادله **عبر البوّابة وحدَها**:
// سرُّ العميل عندها، والويبُ لا يكلّم خادماً غيرَها (`web/AGENTS.md`).

export type SessionResult =
  | { ok: true; accessToken: string; expiresIn: number; idToken?: string }
  | { ok: false; failure: "rejected" | "unavailable" };

export async function createSession(input: {
  code: string;
  codeVerifier: string;
  redirectUri: string;
}): Promise<SessionResult> {
  try {
    const { data, response } = await createGatewayClient().POST("/api/v1/session", {
      body: {
        code: input.code,
        code_verifier: input.codeVerifier,
        redirect_uri: input.redirectUri,
      },
    });
    if (data) {
      return {
        ok: true,
        accessToken: data.access_token,
        expiresIn: data.expires_in,
        idToken: data.id_token,
      };
    }
    // **رمزٌ خاطئٌ ومُستعمَلٌ ومنتهٍ واحد**: البوّابةُ لا تُفرّقها بقصد.
    if (response?.status === 400) return { ok: false, failure: "rejected" };
    return { ok: false, failure: "unavailable" };
  } catch {
    return { ok: false, failure: "unavailable" };
  }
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
