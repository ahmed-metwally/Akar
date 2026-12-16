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
  rejected = false,
  stalePage = false,
}: {
  listings: readonly ListingCardView[];
  unavailable?: boolean;
  /** البوّابةُ ردّت الطلبَ نفسَه (مرشِّحٌ لا تدعمه الطبقة): بحثٌ يُصحَّح لا عطبٌ يُنتظَر. */
  rejected?: boolean;
  /** صفحةٌ بعد آخر صفحة: السوقُ ليس خالياً، الرابطُ قديم. */
  stalePage?: boolean;
}) {
  if (rejected) {
    return (
      <section className="empty">
        <h2 className="empty__title">هذا البحث غيرُ مدعوم</h2>
        <p className="empty__body">
          أحدُ المرشِّحات لا تدعمه المنصةُ بعد. امسح المرشِّحات وابدأ من الغرض
          والمركز — وإعادةُ المحاولة بنفس الرابط لن تُغيّر شيئاً.
        </p>
        <a className="btn" href="/listings">
          ابدأ من جديد
        </a>
      </section>
    );
  }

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

  // **وصفحةٌ بعد النهاية ليست سوقاً خالياً.** كان رابطٌ قديمٌ لـ`?page=4` يُظهر
  // «لا إعلانات معروضة بعد» بجوار «الصفحةُ السابقة» ويدعو إلى حفظ بحث — فيقرأ
  // الباحثُ غيابَ المعروض حيث لا غياب.
  if (stalePage && listings.length === 0) {
    return (
      <section className="empty">
        <h2 className="empty__title">لا نتائجَ في هذه الصفحة</h2>
        <p className="empty__body">
          الرابطُ يشير إلى صفحةٍ بعد آخر النتائج. ارجع إلى الصفحة الأولى لترى
          المعروضَ كلَّه.
        </p>
        <a className="btn" href="/listings">
          الصفحةُ الأولى
        </a>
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
