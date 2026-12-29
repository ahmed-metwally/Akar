import { createGatewayClient } from "./client";
import type { components } from "./schema";

export type ListingSummary = components["schemas"]["ListingSummary"];
export type ListingDetail = components["schemas"]["ListingDetail"];
export type ListingPage = components["schemas"]["ListingPage"];

/** ما يصل من عنوان الصفحة. أسماؤه أسماءُ الواجهة لا أسماءُ العقد. */
export type SeekerQuery = {
  q?: string;
  purpose?: string;
  /** معرّفُ المحافظة المختارة — يُستعمل حين لا مركزَ بعدها. */
  governorate?: string;
  /**
   * معرّفُ العقدة المُرشَّح بها: مركزٌ إن اختير، وإلا محافظتُه.
   *
   * **ومعرّفٌ لا اسم** (MELK-0038): أسماءُ المراكز تتكرّر بين المحافظات، فنصٌّ
   * مثل «قسم أول» لا يُعرِّف موضعاً في مصر كلِّها. والترشيحُ على المعرّف يشمل
   * العقدةَ وما تحتها.
   */
  areaId?: string;
  type?: string;
  /** نطاقٌ مُسمّى من شريط الواجهة. يُترجَم إلى حدّين، ويغلبه الحدّان الصريحان. */
  budget?: string;
  minPrice?: string;
  maxPrice?: string;
  /**
   * `developments` لقسم المطوّرين، وما عداه خلاصةُ الملّاك.
   *
   * **والفصلُ ضابطٌ لا تصنيف** (MELK-0012): «الوسمُ وحده لا يمنع الغرق؛
   * الفصلُ يمنعه». ووسيطُ السعر منفصلٌ كذلك، وإلا رفع المخزونُ الجديدُ
   * وسيطَ المبنى فبدت إعلاناتُ الملّاك أرخصَ من السوق وهي ليست كذلك.
   */
  section?: string;
  minRooms?: string;
  minBathrooms?: string;
  finishing?: string;
  minArea?: string;
  maxArea?: string;
  sort?: string;
  page?: string;
  /** حجمُ الصفحة. والخدمةُ تقصّه إلى حدِّها (`LISTING_PAGE_SIZE_MAX`، 50). */
  pageSize?: number;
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
const SORTS = new Set([
  "newest", "price_asc", "price_desc", "area_asc", "area_desc",
]);

const FINISHING = new Set(["core_only", "semi_finished", "finished"]);

/** رقمٌ موجبٌ يُرسَل، وما عداه يُحذف — الرابطُ يأتي من خارجنا. */
function positive(raw?: string) {
  if (!raw) return undefined;
  const value = Number(raw);
  return Number.isFinite(value) && value > 0 ? String(value) : undefined;
}

/**
 * الصفحةُ الأولى حين يكون الرقم غائباً أو غيرَ رقم. والعقدُ يأخذ عدداً لا نصّاً.
 *
 * **ومُصدَّرٌ ليُختبَر**: ترجمةُ عنوانِ صفحةٍ يكتبه إنسانٌ بيده إلى معامِلِ عقدٍ هي
 * بالضبط ما يُدخل `page=0` أو `page=abc` إلى الطلب — فاختبارُه في
 * `listings.test.ts`.
 */
export function pageNumber(raw?: string): number {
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
          ...(query.section ? { section: query.section } : {}),
          ...(query.areaId ? { area_id: query.areaId } : {}),
          property_type: query.type,
          // **الحدّان الصريحان يغلبان النطاقَ المُسمّى.** شريطُ الواجهة يُرسل
          // `budget`، ولوحةُ السعر تُرسل حدّين — ولو جُمعا بلا أولويةٍ لظهر
          // للباحث سعرٌ غيرُ الذي كتبه بيده.
          ...priceRange(query.budget),
          ...(positive(query.minPrice) ? { min_price: positive(query.minPrice) } : {}),
          ...(positive(query.maxPrice) ? { max_price: positive(query.maxPrice) } : {}),
          ...(positive(query.minRooms) ? { min_rooms: Number(query.minRooms) } : {}),
          ...(positive(query.minBathrooms)
            ? { min_bathrooms: Number(query.minBathrooms) }
            : {}),
          ...(query.finishing && FINISHING.has(query.finishing)
            ? { finishing: query.finishing }
            : {}),
          ...(positive(query.minArea) ? { min_area: positive(query.minArea) } : {}),
          ...(positive(query.maxArea) ? { max_area: positive(query.maxArea) } : {}),
          page: pageNumber(query.page),
          ...(query.pageSize && query.pageSize > 0 ? { page_size: query.pageSize } : {}),
        },
      },
    });
    return error ? null : (data ?? null);
  });
}

/** ما تعرضه الخريطة: الدبابيسُ المجموعة، والعددُ الكلّيُّ الذي وافق البحث. */
export type MapResults = { items: ListingSummary[]; total: number };

/** أقصى ما تجمعه الخريطةُ في طلبٍ واحد: عشرون صفحةً من خمسين. */
export const MAP_PAGE_SIZE = 50;
export const MAP_MAX_PAGES = 20;

/**
 * كلُّ ما وافق البحثَ للخريطة، لا أحدثُ صفحة (تذكرة 281).
 *
 * **وصفحاتٌ لا طلبٌ واحد**: العقدُ لا يحمل اليوم بحثاً بحدود الشاشة (`bbox`)،
 * والخدمةُ تقصّ الصفحةَ عند خمسين. فتُطلب الأولى لتُعرف الجملة، ثم الباقي معاً.
 * **وبحدٍّ أعلى معلَن** (ألفُ دبوس): ما زاد تقوله الصفحةُ بعددٍ لا بسكوت. وحين
 * يُبنى البحثُ بحدود الشاشة يحلّ محلَّ هذا كلِّه.
 *
 * `null` إن لم تُجب البوّابةُ على الأولى. وصفحةٌ لاحقةٌ سقطت تُنقص الدبابيسَ
 * ولا تُسقط الخريطة — والعددُ المعروضُ يكشف النقص.
 */
export async function searchForMap(query: SeekerQuery): Promise<MapResults | null> {
  const first = await searchListings({ ...query, page: "1", pageSize: MAP_PAGE_SIZE });
  if (!first) return null;
  const size = first.page_size > 0 ? first.page_size : MAP_PAGE_SIZE;
  const pages = Math.min(Math.ceil(first.total / size), MAP_MAX_PAGES);
  const rest = await Promise.all(
    Array.from({ length: Math.max(0, pages - 1) }, (_, i) =>
      searchListings({ ...query, page: String(i + 2), pageSize: MAP_PAGE_SIZE }),
    ),
  );
  const items = [first, ...rest].flatMap((page) => page?.items ?? []);
  return { items, total: first.total };
}

/** إعلانٌ واحد، أو `null` إن لم يكن منشوراً أو لم تُجب البوّابة. */
/**
 * نتيجةُ طلب إعلانٍ بعينه — **وثلاثتُها مختلفة**:
 *
 *   · `found`  — الإعلانُ موجودٌ ومعه بياناتُه.
 *   · `missing`— البوّابةُ أجابت ولا إعلانَ بهذا المعرّف ⇒ 404 صحيحة.
 *   · `down`   — البوّابةُ لم تُجب ⇒ **200 وحالةُ انقطاع، لا 404**.
 *
 * **ولماذا يُفصَل الأخيران**: رابطُ إعلانٍ حيٍّ يُجيب 404 أثناء انقطاعٍ عابر
 * يُسقطه الزاحفُ من فهرسه، ولا يعود إلا بعد زحفٍ آخرَ قد يتأخّر أسابيع. وهذا
 * بعينه الأصلُ الذي لأجله اختير الويبُ أولاً (MELK-0029 §٢). و`getListing`
 * كانت تُرجع `null` للحالتين، فتنادي الصفحةُ `notFound()` على انقطاع.
 */
export type ListingLookup =
  | { state: "found"; listing: ListingDetail }
  | { state: "missing" }
  | { state: "down" };

export async function lookupListing(id: string): Promise<ListingLookup> {
  try {
    const { data, error } = await createGatewayClient().GET(
      "/api/v1/listings/{listing_id}",
      { params: { path: { listing_id: id } } },
    );
    if (error || !data) return { state: "missing" };
    return { state: "found", listing: data };
  } catch {
    // عطبُ النقل: عنوانٌ لا يُحلّ، أو رفضُ اتصال. وليس غياباً.
    return { state: "down" };
  }
}

/** @deprecated استعمل `lookupListing`: هذه تُسوّي الانقطاعَ بالغياب. */
export async function getListing(id: string): Promise<ListingDetail | null> {
  const found = await lookupListing(id);
  return found.state === "found" ? found.listing : null;
}
