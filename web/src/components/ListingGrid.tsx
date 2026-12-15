import { ListingCard, type ListingCardView } from "./ListingCard";

/**
 * حالةُ «لا نتائج» تقود إلى حفظ بحثٍ لا إلى طريقٍ مسدود (MELK-0011).
 */
export function ListingGrid({
  listings,
}: {
  listings: readonly ListingCardView[];
}) {
  if (listings.length === 0) {
    return (
      <section className="empty">
        <h2 className="empty__title">لا إعلانات معروضة بعد</h2>
        <p className="empty__body">
          احفظ بحثك، ونُنبّهك عند أول إعلانٍ مطابق — فلا تحتاج أن تعود تتفقّد.
        </p>
        <a className="btn" href="/saved">
          احفظ هذا البحث
        </a>
      </section>
    );
  }

  return (
    <div className="grid grid--listings">
      {listings.map((listing) => (
        <ListingCard key={listing.id} listing={listing} />
      ))}
    </div>
  );
}
