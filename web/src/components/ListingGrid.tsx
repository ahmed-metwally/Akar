import { ListingCard, type ListingCardView } from "./ListingCard";
import { btnClass } from "./Btn";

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
      <section className="rounded-card border border-dashed border-edge bg-mist px-8 py-[52px] text-center">
        <h2 className="mb-2.5 text-xl text-title">تعذّر عرضُ الإعلانات الآن</h2>
        <p className="mx-auto mb-[22px] max-w-[54ch] text-[14.5px] text-muted">
          الخللُ عندنا لا في بحثك، ولا نعرض لك نتائجَ قديمة بدلاً منها. أعِد
          المحاولة بعد قليل.
        </p>
      </section>
    );
  }

  if (listings.length === 0) {
    return (
      <section className="rounded-card border border-dashed border-edge bg-mist px-8 py-[52px] text-center">
        <h2 className="mb-2.5 text-xl text-title">لا إعلانات معروضة بعد</h2>
        <p className="mx-auto mb-[22px] max-w-[54ch] text-[14.5px] text-muted">
          احفظ بحثك، ونُنبّهك عند أول إعلانٍ مطابق — فلا تحتاج أن تعود تتفقّد.
        </p>
        <a className={btnClass()} href="/saved">
          احفظ هذا البحث
        </a>
      </section>
    );
  }

  // **ثلاثةُ أعمدةٍ مصرَّحٌ بها لا `auto-fill`.** التعبئةُ التلقائية تُعطي
  // أربعةً على الشاشة العريضة، فتترك ستةَ إعلاناتٍ صفّاً ثانياً فيه اثنان
  // وفراغاً بعرض عمودين. وثلاثةٌ تقسم الستةَ صفّين تامّين.
  return (
    <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
      {listings.map((listing) => (
        <ListingCard key={listing.id} listing={listing} />
      ))}
    </div>
  );
}
