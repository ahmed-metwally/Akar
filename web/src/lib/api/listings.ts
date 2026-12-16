import { createGatewayClient } from "./client";
import type { components } from "./schema";

export type ListingSummary = components["schemas"]["ListingSummary"];
export type ListingDetail = components["schemas"]["ListingDetail"];
export type ListingPage = components["schemas"]["ListingPage"];

/** ما يصل من عنوان الصفحة. أسماؤه أسماءُ الواجهة لا أسماءُ العقد. */
export type SeekerQuery = {
  q?: string;
  purpose?: string;
  markaz?: string;
  type?: string;
  budget?: string;
  sort?: string;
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
 * الترتيباتُ التي تقبلها الخدمة. وما سواها يُحذف من الطلب بدل إرساله:
 * `?sort=مساحة` يصل الخدمةَ فتسقط على الافتراض، لكن إرسالَه يجعل الرابطَ
 * يَعِد بما لا يحدث.
 */
const SORTS = new Set(["newest", "price_asc", "price_desc"]);

/** الصفحةُ الأولى حين يكون الرقم غائباً أو غيرَ رقم. والعقدُ يأخذ عدداً لا نصّاً. */
function pageNumber(raw?: string): number {
  const value = Number(raw);
  return Number.isInteger(value) && value > 0 ? value : 1;
}

/**
 * عطبُ النقل يصير `null` كعطب البوّابة.
 *
 * **ولا يُترك يُرمى**: البوّابةُ غيرُ المحلولة أو المرفوضة يرميها العميلُ
 * المولَّد استثناءً — لا تصل في `error` — فتسقط الصفحةُ كلُّها بـ500 بدل أن
 * تقول «تعذّر العرض». أمسك هذا فحصُ `check:ssr` على عنوانٍ لا يُحلّ، وكان
 * سيظهر في الإنتاج أولَ مرةٍ تتعثّر فيها الشبكة.
 *
 * والسقوطُ هنا صامتٌ عمداً: الزائرُ يرى رسالةً مفهومة، والسببُ مكانُه سجلُّ
 * الخادم لا شاشتُه.
 */
async function unreachableAsNull<T>(call: () => Promise<T | null>) {
  try {
    return await call();
  } catch {
    return null;
  }
}

/**
 * نتائجُ البحث، أو `null` حين لا تُجيب البوّابة.
 *
 * **و`null` ليس «لا نتائج»**: صفحةٌ فارغة تقول للباحث إنّ بحثه لم يوافق شيئاً،
 * وانقطاعُ البوّابة يقول إنّ المنصة لا تعرف. وخلطُهما يجعل عطباً عابراً يبدو
 * سوقاً خالياً — فيحفظ الباحثُ بحثاً لن يُنبَّه عليه، أو ينصرف.
 */
export async function searchListings(query: SeekerQuery): Promise<ListingPage | null> {
  return unreachableAsNull(async () => {
    const { data, error } = await createGatewayClient().GET("/api/v1/listings/search", {
      params: {
        query: {
          // الفراغُ يُحذف: `?q=` في الرابط ليس بحثاً عن لا شيء.
          ...(query.q?.trim() ? { q: query.q.trim() } : {}),
          ...(query.sort && SORTS.has(query.sort) ? { sort: query.sort } : {}),
          purpose: query.purpose,
          markaz: query.markaz,
          property_type: query.type,
          ...priceRange(query.budget),
          page: pageNumber(query.page),
        },
      },
    });
    return error ? null : (data ?? null);
  });
}

/** إعلانٌ واحد، أو `null` إن لم يكن منشوراً أو لم تُجب البوّابة. */
export async function getListing(id: string): Promise<ListingDetail | null> {
  return unreachableAsNull(async () => {
    const { data, error } = await createGatewayClient().GET(
      "/api/v1/listings/{listing_id}",
      { params: { path: { listing_id: id } } },
    );
    return error ? null : (data ?? null);
  });
}
