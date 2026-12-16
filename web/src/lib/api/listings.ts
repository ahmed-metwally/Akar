import { createGatewayClient, GatewayClientMisuse } from "./client";
import type { components } from "./schema";

export type ListingSummary = components["schemas"]["ListingSummary"];
export type ListingDetail = components["schemas"]["ListingDetail"];
export type ListingPage = components["schemas"]["ListingPage"];

/** ما يصل من عنوان الصفحة. أسماؤه أسماءُ الواجهة لا أسماءُ العقد. */
export type SeekerQuery = {
  purpose?: string;
  markaz?: string;
  type?: string;
  budget?: string;
  page?: string;
};

/**
 * `0-500000` من نطاقات الواجهة إلى رقمين في العقد.
 *
 * والترجمةُ هنا موضعٌ واحد: عنوانُ الصفحة ملكُ الواجهة ويُقرأ بالعين
 * (`?budget=1000000-2000000`)، والعقدُ يأخذ رقمين صريحين. ولو تسرّب نصُّ
 * النطاق إلى العقد لصار شكلُ النصّ جزءاً منه، وتغييرُ نطاقٍ في الواجهة يصير
 * تغييرَ عقد.
 */
export function priceRange(budget?: string) {
  if (!budget) return {};
  const [low, high] = budget.split("-");
  const range: { min_price?: string; max_price?: string } = {};
  if (low && Number.isFinite(Number(low))) range.min_price = low;
  if (high && Number.isFinite(Number(high))) range.max_price = high;
  return range;
}

/**
 * الصفحةُ الأولى حين يكون الرقم غائباً أو غيرَ رقم. والعقدُ يأخذ عدداً لا نصّاً.
 *
 * ومُصدَّرٌ ليُختبَر: ترجمةُ عنوانِ صفحةٍ يكتبه إنسانٌ بيده إلى معامِلِ عقدٍ هي
 * بالضبط ما يُدخل `page=0` أو `page=abc` إلى الطلب.
 */
export function pageNumber(raw?: string): number {
  const value = Number(raw);
  return Number.isInteger(value) && value > 0 ? value : 1;
}

/**
 * جوابُ البوّابة في أربع حالات، لا في قيمةٍ واحدة.
 *
 * **و`null` واحدةٌ لثلاثٍ كانت عطباً**: غيرُ الموجود، والمرشِّحُ المرفوض،
 * وانقطاعُ البوّابة كلُّها كانت `null` — فكان رابطُ إعلانٍ حيٍّ يُجيب 404 أثناء
 * انقطاعٍ عابر (وصفحةٌ مفهرسةٌ تُقرأ 404 يُسقطها الزاحف)، وكان المرشِّحُ الذي
 * يردّه العقد بـ400 يُقرأ «الخللُ عندنا لا في بحثك» وينصح بإعادةِ محاولةٍ لن
 * تنجح. فصارت الحالاتُ مسمّاة.
 */
export type Fetched<T> =
  | { state: "ok"; data: T }
  | { state: "absent" }
  | { state: "rejected" }
  | { state: "unavailable" };

/**
 * عطبُ النقل يصير `unavailable`، **ويُسجَّل**.
 *
 * البوّابةُ غيرُ المحلولة أو المرفوضة يرميها العميلُ المولَّد استثناءً — لا تصل
 * في `error` — فتسقط الصفحةُ كلُّها بـ500 بدل أن تقول «تعذّر العرض».
 *
 * **والسقوطُ لا يُبتلع صامتاً**: كان `catch {}` يكتم كلَّ شيء، فكان
 * `GATEWAY_BASE_URL` غيرُ المضبوط في الإنتاج يُعطي 200 ورسالةً مطمئنةً **بلا
 * سطرٍ واحدٍ في السجل** — والحارسُ `GatewayClientMisuse` مُبطَلٌ لأنه يُرمى من
 * داخل هذه الـ`try`. فسوءُ الإعداد يُعاد رميُه ليسقط ظاهراً، وما سواه يُسجَّل.
 */
async function fetched<T>(
  what: string,
  call: () => Promise<Fetched<T>>,
): Promise<Fetched<T>> {
  try {
    return await call();
  } catch (cause) {
    if (cause instanceof GatewayClientMisuse) throw cause;
    console.error(`[gateway] ${what}:`, cause);
    return { state: "unavailable" };
  }
}

/** 4xx جوابٌ عن الطلب، و5xx عطبٌ في البوّابة. و404 غيابٌ لا عطب. */
function byStatus<T>(status: number): Fetched<T> {
  if (status === 404) return { state: "absent" };
  if (status >= 400 && status < 500) return { state: "rejected" };
  return { state: "unavailable" };
}

/**
 * نتائجُ البحث.
 *
 * **و`absent` ليس «لا نتائج»**: صفحةٌ فارغة تقول للباحث إنّ بحثه لم يوافق شيئاً،
 * وانقطاعُ البوّابة يقول إنّ المنصة لا تعرف. وخلطُهما يجعل عطباً عابراً يبدو
 * سوقاً خالياً — فيحفظ الباحثُ بحثاً لن يُنبَّه عليه، أو ينصرف.
 */
export async function searchListings(
  query: SeekerQuery,
): Promise<Fetched<ListingPage>> {
  return fetched("listings/search", async () => {
    const { data, error, response } = await createGatewayClient().GET(
      "/api/v1/listings/search",
      {
        params: {
          query: {
            purpose: query.purpose,
            markaz: query.markaz,
            property_type: query.type,
            ...priceRange(query.budget),
            page: pageNumber(query.page),
          },
        },
      },
    );
    if (error !== undefined || data === undefined) return byStatus(response.status);
    return { state: "ok", data };
  });
}

/** إعلانٌ واحد. وغيرُ المنشور لا يُفرَّق عن غير الموجود: الفرقُ نفسُه معلومة. */
export async function getListing(id: string): Promise<Fetched<ListingDetail>> {
  return fetched(`listings/${id}`, async () => {
    const { data, error, response } = await createGatewayClient().GET(
      "/api/v1/listings/{listing_id}",
      { params: { path: { listing_id: id } } },
    );
    if (error !== undefined || data === undefined) return byStatus(response.status);
    return { state: "ok", data };
  });
}
