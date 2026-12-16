import { PROPERTY_TYPES } from "@/lib/search-filters";
import type { ListingSummary } from "@/lib/api/listings";
import type { Purpose } from "@/lib/display";
import type { ListingCardView } from "@/components/ListingCard";

/**
 * تسمياتُ الأنواع **من موضعٍ واحد**: `PROPERTY_TYPES` هي ما يُعرض في المرشِّح
 * وما يُقرأ على البطاقة. ونسختان تعنيان أن إضافةَ نوعٍ إلى المعجم تظهر في
 * المرشِّح وتبقى إنجليزيةً على البطاقة — أو العكس.
 */
const TYPE_LABEL: Record<string, string> = Object.fromEntries(
  PROPERTY_TYPES.map((type) => [type.value, type.label]),
);

const UNIT_LABEL: Record<string, string> = { sqm: "م²", feddan: "فدان" };

export function typeLabel(value: string) {
  return TYPE_LABEL[value] ?? value;
}

export function unitLabel(value: string) {
  return UNIT_LABEL[value] ?? value;
}

/**
 * عنوانُ الإعلان **مُشتقٌّ لا مكتوب**: «شقة في الزقازيق».
 *
 * ولا حقلَ عنوانٍ في العقد بقصد: عنوانٌ يكتبه المُعلِن هو أولُ موضعٍ يدخل منه
 * ما مُنع في غيره — رقمُ تليفونٍ، ودعوى «موثَّق»، ونصُّ تسويق. والمُشتقُّ يصف
 * ولا يَعِد.
 */
export function listingTitle(listing: ListingSummary) {
  return `${typeLabel(listing.property_type)} في ${listing.markaz}`;
}

export function toCardView(listing: ListingSummary): ListingCardView {
  const rooms = listing.attributes?.rooms;
  return {
    id: String(listing.listing_id),
    title: listingTitle(listing),
    markaz: listing.markaz,
    purpose: (listing.purpose === "rent" ? "rent" : "sale") as Purpose,
    price: Number(listing.price),
    rooms: typeof rooms === "number" ? rooms : null,
    // ورقمٌ لا يُقرأ يصير `null` لا `NaN`: البطاقةُ تعرف كيف تُخفي الغائب،
    // ولا تعرف كيف تطبع `NaN` — والعقدُ يحمل المساحةَ نصّاً.
    areaSize: Number.isFinite(Number(listing.area_size))
      ? Number(listing.area_size)
      : null,
    areaUnit: unitLabel(listing.area_unit),
  };
}
