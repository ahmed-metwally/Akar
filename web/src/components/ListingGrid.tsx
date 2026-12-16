import { ListingCard, type ListingCardView } from "./ListingCard";

/**
 * حالةُ «لا نتائج» تقود إلى حفظ بحثٍ لا إلى طريقٍ مسدود (MELK-0011).
 *
 * **و«لا نتائج» غيرُ «لم تُجب البوّابة».** صفحةٌ فارغة تقول للباحث إنّ بحثه لم
 * يوافق شيئاً، وانقطاعُ البوّابة يقول إنّ المنصة لا تعرف. وخلطُهما يجعل عطباً
 * عابراً يبدو سوقاً خالياً: يحفظ الباحثُ بحثاً لن يُنبَّه عليه، أو ينصرف وهو
 * يظنّ أن لا شيءَ هنا.
 */
export function ListingGrid({
  listings,
  unavailable = false,
}: {
  listings: readonly ListingCardView[];
  unavailable?: boolean;
}) {
  if (unavailable) {
    return (
      <section className="empty">
        <h2 className="empty__title">تعذّر عرضُ الإعلانات الآن</h2>
        <p className="empty__body">
          الخللُ عندنا لا في بحثك، ولا نعرض لك نتائجَ قديمة بدلاً منها. أعِد
          المحاولة بعد قليل.
        </p>
      </section>
    );
  }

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
