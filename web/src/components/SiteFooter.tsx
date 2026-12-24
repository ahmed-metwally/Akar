import { fetchAreasWithListings, fetchGovernorates } from "@/lib/api/areas";

/**
 * ذيلُ الموقع.
 *
 * بُني على شكل ذيول منصات العقار المصرية، **ومُكيَّفٌ لا منسوخ**. وما حُذف
 * أهمُّ ممّا بقي:
 *
 * - **لا عمودَ كمبوندات ولا مطوّرين**: لا كمبوندَ ولا مطوّرَ على المنصة اليوم
 *   (MELK-0012 لم يُبنَ بعد). وعمودٌ تملؤه أسماءٌ لا تخصّنا زينةٌ تكذب.
 * - **ولا شارات متاجر التطبيقات**: لا تطبيقَ بعد (MELK-0029 أجّل فلاتر).
 *   وشارةٌ لا تَنقر وعدٌ لا يُوفى.
 * - **ولا أيقونات تواصلٍ اجتماعي**: لا حساباتٍ بعد، وأيقونةٌ ميتة أسوأ من
 *   غيابها.
 * - **ولا «الأكثر بحثاً»**: لا بياناتِ بحثٍ بعد، والعبارةُ دعوى لا تسمية.
 *
 * ═══ والأعمدةُ تُبنى من المخزون لا من قائمةٍ مكتوبةٍ بيد ═══
 *
 * كانت أعمدةُ «تصفَّح بالمركز» و«للبيع» و«للإيجار» مكتوبةً بأسماء مراكزِ
 * محافظةٍ بعينها. وذلك **ينحاز إلى مكانٍ بلا سبب** في منصةٍ تغطّي مصر كلَّها،
 * **ويَعِد بمخزونٍ قد لا يوجد**: رابطُ «عقاراتٌ للبيع في س» يفتح على «لا
 * إعلانات معروضة بعد».
 *
 * فالمصدرُ الآن `‎/areas/with-listings‎` مرتَّباً بالعدد: ما فيه إعلانٌ فعلاً،
 * ينمو مع السوق بلا يدٍ تكتب. وحين لا مخزونَ بعد، تُعرض المحافظاتُ بترتيبها
 * الإداري المحايد — **تصفُّحٌ لا دعوى**، ولا يُقال عنها «الأكثر» شيئاً.
 */
const COLUMN = 8;

/** ما يُعرض في أعمدة التصفُّح: عقدةٌ باسمها ومعرّفها. */
export type FooterPlace = { id: string; name_ar: string };

/**
 * جلبُ البيانات منفصلٌ عن عرضها **كي يبقى الذيلُ قابلاً للفحص**: مكوّنٌ
 * `async` يقرأ الشبكة لا يُركَّب في jsdom، فكان فحصُ «لا شاراتِ متاجر ولا
 * تواصلَ اجتماعي» يسقط — وهو فحصٌ يحرس وعداً لا تنسيقاً.
 */
export async function SiteFooter() {
  const [withListings, governorates] = await Promise.all([
    fetchAreasWithListings("1,2"),
    fetchGovernorates(),
  ]);

  const stocked = withListings.slice(0, COLUMN);
  // الاحتياطُ محايد: أولُ ثمانٍ بترتيب الشجرة، لا «الكبرى» باختيارنا.
  const browse: FooterPlace[] = stocked.length
    ? stocked
    : governorates.slice(0, COLUMN);

  return <SiteFooterView browse={browse} />;
}

export function SiteFooterView({ browse }: { browse: readonly FooterPlace[] }) {
  return (
    <footer className="w-full bg-shell text-on-dark">
      <div className="mx-auto grid max-w-[1180px] gap-10 px-6 py-14 sm:grid-cols-2 lg:grid-cols-4">
        <section className="">
          <h2 className="mb-4 border-b border-on-dark/15 pb-3 font-display text-body font-bold text-brand">تصفَّح بالمكان</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.map((a) => (
              <li key={a.id}>
                <a className="text-on-dark hover:text-brand" href={`/listings?area_id=${encodeURIComponent(a.id)}`}>{a.name_ar}</a>
              </li>
            ))}
          </ul>
        </section>

        <section className="">
          <h2 className="mb-4 border-b border-on-dark/15 pb-3 font-display text-body font-bold text-brand">للبيع</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.slice(0, 6).map((a) => (
              <li key={a.id}>
                <a className="text-on-dark hover:text-brand" href={`/listings?purpose=sale&area_id=${encodeURIComponent(a.id)}`}>
                  عقاراتٌ للبيع في {a.name_ar}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="">
          <h2 className="mb-4 border-b border-on-dark/15 pb-3 font-display text-body font-bold text-brand">للإيجار</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.slice(0, 6).map((a) => (
              <li key={a.id}>
                <a className="text-on-dark hover:text-brand" href={`/listings?purpose=rent&area_id=${encodeURIComponent(a.id)}`}>
                  عقاراتٌ للإيجار في {a.name_ar}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="">
          <h2 className="mb-4 border-b border-on-dark/15 pb-3 font-display text-body font-bold text-brand">المنصّة</h2>
          <ul className="grid gap-2.5 text-small">
            <li><a className="text-on-dark hover:text-brand" href="/owners">مالكُ عقار</a></li>
            <li><a className="text-on-dark hover:text-brand" href="/developers">مطوّرٌ عقاري</a></li>
            <li><a className="text-on-dark hover:text-brand" href="/about">عن مِلْك</a></li>
            <li><a className="text-on-dark hover:text-brand" href="/blog">المدوّنة</a></li>
            <li><a className="text-on-dark hover:text-brand" href="/contact">تواصل معنا</a></li>
            <li><a className="text-on-dark hover:text-brand" href="/account">الدخول والتسجيل</a></li>
          </ul>
        </section>
      </div>

      <div className="border-t border-on-dark/15">
        <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-between gap-3 px-6 py-5 text-micro text-on-dark">
          <span data-brand className="font-display text-small text-on-dark">مِلْك — سوقُ العقارات في مصر</span>
          <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
        </div>
      </div>
    </footer>
  );
}
