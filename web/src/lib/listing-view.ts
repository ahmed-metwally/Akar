import type { ListingSummary } from "@/lib/api/listings";
import type { Purpose } from "@/lib/display";
import type { ListingCardView } from "@/components/ListingCard";

const TYPE_LABEL: Record<string, string> = {
  apartment: "شقة",
  house: "بيت",
  villa: "فيلا",
  building_land: "أرض بناء",
  farm_land: "أرض زراعية",
  shop: "محل",
};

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
    reference: listing.reference,
    title: listingTitle(listing),
    markaz: listing.markaz,
    purpose: (listing.purpose === "rent" ? "rent" : "sale") as Purpose,
    price: Number(listing.price),
    rooms: typeof rooms === "number" ? rooms : null,
    areaSize: Number(listing.area_size),
    areaUnit: unitLabel(listing.area_unit),
  };
}
