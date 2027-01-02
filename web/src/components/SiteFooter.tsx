import { fetchAreasWithListings, fetchGovernorates } from "@/lib/api/areas";
import { getT } from "@/lib/i18n/server";
import { localHref, type Locale } from "@/lib/i18n/locale";
import { makeT } from "@/lib/i18n/translate";
import { AreaIcon, GridIcon, HomeIcon, MailIcon, PinIcon, ScaleIcon, SealIcon, ShieldIcon } from "./icons";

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
 *   غيابها. (والشريطُ العلويُّ يعرض رموزَها بلا روابط — وهو موضعُ زينةٍ، وهذا
 *   موضعُ وعد.)
 * - **ولا نشرةٍ بريدية**: لا موضعَ يُحفظ فيه البريد. وصندوقٌ يبتلع عنوانَك
 *   ولا يصل إلى أحدٍ أسوأُ من غيابه.
 * - **ولا «الأكثر بحثاً»**: لا بياناتِ بحثٍ بعد، والعبارةُ دعوى لا تسمية.
 *
 * ═══ والأعمدةُ تُبنى من المخزون لا من قائمةٍ مكتوبةٍ بيد ═══
 *
 * كانت أعمدةُ «تصفَّح بالمركز» و«للبيع» و«للإيجار» مكتوبةً بأسماء مراكزِ
 * محافظةٍ بعينها. وذلك **ينحاز إلى مكانٍ بلا سبب** في منصةٍ تغطّي مصر كلَّها،
 * **ويَعِد بمخزونٍ قد لا يوجد**: رابطُ «عقاراتٌ للبيع في س» يفتح على «لا
 * إعلانات معروضة بعد».
 *
 * ═══ والأرضيةُ فاتحةٌ وشريطُها السفليُّ داكن ═══
 *
 * من نموذج مالك المنتج (٢٤ ديسمبر ٢٠٢٦). وكان الذيلُ كلُّه داكناً فيقطع
 * الصفحةَ قطعاً حادّاً تحت شريطِ ذكاء السوق البنفسجيِّ الفاتح. والفاتحُ يصل،
 * والشريطُ السفليُّ الداكنُ يُغلق الصفحةَ بخطٍّ واحد.
 *
 * ولا هاتفَ في هذا الذيل وإن كان في الشريط العلويّ: السطرُ الذي تحته يقول «لا
 * يُعرض رقمُ تليفونٍ على أي صفحة» — وهي قاعدةٌ عن أرقام الملّاك، لكنّ رقماً
 * بجوارها يقرؤه الزائرُ تناقضاً.
 *
 * فالمصدرُ الآن `‎/areas/with-listings‎` مرتَّباً بالعدد: ما فيه إعلانٌ فعلاً،
 * ينمو مع السوق بلا يدٍ تكتب. وحين لا مخزونَ بعد، تُعرض المحافظاتُ بترتيبها
 * الإداري المحايد — **تصفُّحٌ لا دعوى**، ولا يُقال عنها «الأكثر» شيئاً.
 */
const COLUMN = 8;

/** ما يُعرض في أعمدة التصفُّح: عقدةٌ باسمها ومعرّفها. */
export type FooterPlace = { id: string; name_ar: string; name_en?: string };

/**
 * جلبُ البيانات منفصلٌ عن عرضها **كي يبقى الذيلُ قابلاً للفحص**: مكوّنٌ
 * `async` يقرأ الشبكة لا يُركَّب في jsdom، فكان فحصُ «لا شاراتِ متاجر ولا
 * تواصلَ اجتماعي» يسقط — وهو فحصٌ يحرس وعداً لا تنسيقاً.
 */
export async function SiteFooter() {
  const [withListings, governorates, { locale }] = await Promise.all([
    fetchAreasWithListings("1,2"),
    fetchGovernorates(),
    getT(),
  ]);

  const stocked = withListings.slice(0, COLUMN);
  // الاحتياطُ محايد: أولُ ثمانٍ بترتيب الشجرة، لا «الكبرى» باختيارنا.
  const browse: FooterPlace[] = stocked.length
    ? stocked
    : governorates.slice(0, COLUMN);

  return <SiteFooterView browse={browse} locale={locale} />;
}

/** **واللغةُ تُمرَّر ولا تُقرأ هنا**: العرضُ متزامنٌ كي يُركَّب في jsdom، والافتراضُ العربية. */
export function SiteFooterView({
  browse,
  locale = "ar",
}: {
  browse: readonly FooterPlace[];
  locale?: Locale;
}) {
  const t = makeT(locale);
  const href = (path: string) => localHref(locale, path);
  const nameOf = (a: FooterPlace) => (locale === "en" && a.name_en ? a.name_en : a.name_ar);
  const linkCls = "text-ink no-underline hover:text-brand-deep hover:underline";
  const headCls =
    "mb-4 flex items-center gap-2 border-b border-hair pb-3 font-display text-body font-bold text-brand-deep";

  return (
    <footer className="w-full bg-mist text-ink">
      <div className="mx-auto grid max-w-[1180px] gap-9 px-6 py-14 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1.15fr_1.15fr_1fr_1.45fr]">
        <section>
          <h2 className={headCls}><MailIcon size={17} /> {t("تواصل معنا")}</h2>
          <ul className="grid gap-2.5 text-small">
            <li><a className={linkCls} href="mailto:hello@melk.eg">hello@melk.eg</a></li>
            <li className="flex items-center gap-2 text-muted">
              <span className="text-brand" aria-hidden="true"><PinIcon size={15} /></span>
              {t("القاهرة — مصر")}
            </li>
            <li><a className={linkCls} href={href("/contact")}>{t("نموذج التواصل")}</a></li>
          </ul>
        </section>

        <section>
          <h2 className={headCls}><PinIcon size={17} /> {t("تصفح بالمكان")}</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.map((a) => (
              <li key={a.id}>
                <a className={linkCls} href={href(`/listings?area_id=${encodeURIComponent(a.id)}`)}>{nameOf(a)}</a>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2 className={headCls}><HomeIcon size={17} /> {t("للبيع")}</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.slice(0, 6).map((a) => (
              <li key={a.id}>
                <a className={linkCls} href={href(`/listings?purpose=sale&area_id=${encodeURIComponent(a.id)}`)}>
                  {t("عقارات للبيع في {name}", { name: nameOf(a) })}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2 className={headCls}><AreaIcon size={17} /> {t("للإيجار")}</h2>
          <ul className="grid gap-2.5 text-small">
            {browse.slice(0, 6).map((a) => (
              <li key={a.id}>
                <a className={linkCls} href={href(`/listings?purpose=rent&area_id=${encodeURIComponent(a.id)}`)}>
                  {t("عقارات للإيجار في {name}", { name: nameOf(a) })}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2 className={headCls}><GridIcon size={16} /> {t("المنصة")}</h2>
          <ul className="grid gap-2.5 text-small">
            <li><a className={linkCls} href={href("/intelligence")}>{t("ذكاء السوق العقاري")}</a></li>
            <li><a className={linkCls} href={href("/owners")}>{t("مالك عقار")}</a></li>
            <li><a className={linkCls} href={href("/developers")}>{t("مطور عقاري")}</a></li>
            <li><a className={linkCls} href={href("/about")}>{t("عن مِلْك")}</a></li>
            <li><a className={linkCls} href={href("/blog")}>{t("المدونة")}</a></li>
            <li><a className={linkCls} href={href("/account")}>{t("الدخول والتسجيل")}</a></li>
          </ul>
        </section>

        {/* عمودُ العلامة في جهة النهاية كما في النموذج. */}
        <section>
          <p className="flex items-center gap-3">
            <span className="grid size-12 shrink-0 place-items-center rounded-[14px] bg-brand-deep text-on-dark" aria-hidden="true">
              <HomeIcon size={26} />
            </span>
            <span className="font-display leading-tight">
              <span className="block text-[1.5rem] font-bold text-brand-deep">MELK</span>
              <span className="block text-[1.25rem] font-bold text-brand-deep">{t("مِلْك")}</span>
            </span>
          </p>
          <p className="mt-3 border-t border-hair pt-3 text-small font-semibold text-brand-deep">
            {t("سوق العقارات في مصر")}
          </p>
          <p className="mt-2 text-small leading-relaxed text-muted">
            {t("نربط بين الملاك والباحثين مباشرة: إعلان من صاحبه، بإثبات ملكية قبل النشر، وتاريخ سعر لا يمحى.")}
          </p>
          <a
            href={href("/intelligence")}
            className="mt-4 inline-flex items-center gap-2 rounded-full border border-brand/40 px-4 py-2 text-small font-semibold text-brand-deep no-underline hover:border-brand-deep hover:bg-brand-wash hover:no-underline"
          >
            <ScaleIcon size={16} />
            {t("ذكاء السوق العقاري")}
          </a>
        </section>
      </div>

      {/* ═══ الشريطُ السفلي ═══
          البراهينُ الأربعةُ **لا تُنقر** فليست روابط: هي وصفُ ما تفعله المنصة
          لا أبوابٌ إلى صفحات. */}
      <div className="bg-shell text-on-dark">
        <div className="mx-auto flex max-w-[1180px] flex-wrap items-center justify-between gap-x-6 gap-y-3 px-6 py-5 text-micro">
          <ul className="flex flex-wrap items-center gap-x-5 gap-y-2">
            {[
              { icon: <PinIcon size={15} />, t: t("أدق البيانات على الخريطة") },
              { icon: <SealIcon size={15} />, t: t("مراجعة واعتماد موثوق") },
              { icon: <ScaleIcon size={15} />, t: t("مؤشرات وتحليلات دقيقة") },
              { icon: <ShieldIcon size={15} />, t: t("بيانات آمنة ومحمية") },
            ].map((c) => (
              <li key={c.t} className="flex items-center gap-2 text-on-dark/85">
                <span className="text-brand-lift" aria-hidden="true">{c.icon}</span>
                {c.t}
              </li>
            ))}
          </ul>
          <span data-brand className="font-display text-small text-on-dark">{t("مِلْك — سوق العقارات في مصر")}</span>
          <span className="text-on-dark/75">{t("التواصل داخل المنصة: لا يعرض رقم تليفون على أي صفحة.")}</span>
        </div>
      </div>
    </footer>
  );
}
