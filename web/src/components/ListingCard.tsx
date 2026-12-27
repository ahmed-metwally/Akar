import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  unitLabel,
  type Purpose,
} from "@/lib/display";
import { PinIcon } from "./icons";

/**
 * ما تعرضه البطاقة. ولا رقمَ تليفون فيها (MELK-0008)، ولا نسبةَ توافق
 * (MELK-0017)، **ولا وسمَ تحقّقٍ لكلِّ إعلان**.
 *
 * وكان فيها `verifiedOwner`. وحذفُه ليس تبسيطاً: MELK-0017 حذف **محور الثقة**
 * كعمودِ مقارنة وأحلّ محلَّه سطراً ثابتاً — «كل العقارات المنشورة على مِلْك
 * مُتحقَّقة بنفس الشرط». ووسمٌ على بطاقةٍ دون أخرى يُعيد بناء السلّم الذي
 * هُدم: الباحثُ يقرأ غيابَه نقصاً، فيصير التحقُّقُ درجاتٍ بغير أن يُقرَّر ذلك.
 * والسطرُ الثابت يُعرض مرةً على الصفحة، لا على كلِّ بطاقة.
 */
export type ListingCardView = {
  id: string;
  reference: string;
  title: string;
  markaz: string;
  purpose: Purpose;
  price: number;
  rooms: number | null;
  areaSize: number | null;
  areaUnit: string;
};

/** بطاقةُ إعلان.
 *
 *  **تملأ ارتفاعَ صفِّها** (`h-full`) والسعرُ يُدفَع إلى أسفلها (`mt-auto`).
 *  وبغيرهما يتبع كلُّ سعرٍ طولَ ما فوقه، فيتراقص على أربعة مستوياتٍ في الصفّ
 *  الواحد — والسعرُ أولُ ما تمسحه العين في شبكةٍ كهذه.
 */
/** بطاقةُ إعلان — **السعرُ عنوانُها لا الصورة**.
 *
 *  المنتجُ قائمٌ على المقارنة قبل التوصية (MELK-0017)، والعينُ تقارن بالسعر
 *  أولاً. وصورةُ العقار ليست ما تملكه مِلْك ولا يملكه غيرُها — فتُعطى شريطاً
 *  هادئاً وتُترك.
 *
 *  **والبياناتُ جدولٌ مصغَّرٌ لا شاراتٍ متناثرة.** الشاراتُ أجملُ منفردةً
 *  وأعجزُ في شبكة: قيمةُ «الغرف» تقع في موضعٍ مختلفٍ في كلِّ بطاقةٍ بحسب طول
 *  ما قبلها، فلا تُقارَن إلا بقراءةِ كلِّ بطاقةٍ على حدة. وبعنوانٍ ثابتٍ فوق
 *  كلِّ عمودٍ تُقرأ الشبكةُ رأسياً.
 *
 *  **ولا وسمَ تحقُّقٍ هنا** (انظر أعلاه): سطرٌ واحدٌ على الصفحة لا ختمٌ على
 *  كلِّ بطاقة.
 */
export function ListingCard({ listing }: { listing: ListingCardView }) {
  // **الخاصيةُ الغائبةُ تُكتب «غير متوفر» ولا تُحذف** (MELK-0016: الاكتمالُ
  // يُعرض ولا يُرتِّب). والمرجعُ يكتب سطراً واحداً «4 bed · 325 m²» ويُسقط ما
  // ينقص — وذلك يُخفي النقصَ بدل أن يُظهره، فلا يُنقل.
  //
  // والعنوانُ فوق القيمة لا بجانبها: بغيره تقع قيمةُ «الغرف» في موضعٍ مختلفٍ
  // في كلِّ بطاقةٍ بحسب طول ما قبلها، فلا تُقارَن الشبكةُ رأسياً.
  const facts = [
    { label: "الغرف", value: attributeOrMissing(listing.rooms) },
    {
      label: "المساحة",
      value:
        listing.areaSize === null
          ? attributeOrMissing(null)
          : `${formatArea(listing.areaSize)} ${unitLabel(listing.areaUnit)}`,
    },
  ];

  return (
    <article className="card group flex h-full flex-col transition-colors hover:border-brand">
      <div className="relative flex aspect-[16/10] items-center justify-center border-b border-hair bg-panel">
        <span className="text-micro text-faint">صورة العقار</span>
        {/* الوسمُ مربّعٌ كحليٌّ في بداية السطر — زاويةٌ حادّةٌ كبقية الواجهة. */}
        <span className="absolute start-0 top-0 bg-shell px-3.5 py-1.5 text-micro font-bold tracking-[0.12em] text-on-dark">
          {purposeLabel(listing.purpose)}
        </span>
      </div>

      <div className="flex flex-1 flex-col p-5">
        {/* المكانُ سطرٌ صغيرٌ ذهبيٌّ فوق العنوان — نسَقُ المرجع. */}
        <p className="flex items-center gap-1.5 text-micro font-bold tracking-[0.12em] text-brand-deep">
          <PinIcon size={13} />
          {listing.markaz}
        </p>

        <a
          href={`/listings/${listing.id}`}
          className="mt-2 font-display text-[1.0625rem] leading-snug text-title hover:text-brand-deep hover:no-underline"
        >
          {listing.title}
        </a>

        <dl className="mt-3 grid grid-cols-2 gap-3 text-start">
          {facts.map((fact) => (
            <div key={fact.label}>
              <dt className="text-micro tracking-[0.1em] text-faint">{fact.label}</dt>
              <dd className="mt-0.5 text-small font-semibold tabular-nums text-ink">
                {fact.value}
              </dd>
            </div>
          ))}
        </dl>

        {/* ═══ السطرُ الأخير: السعرُ والرقمُ وزرُّ الفتح ═══

            المرجعُ يضع هنا «اسأل عن السعر». ولا يُنقل: مِلْك قائمةٌ على عرض
            السعر وتاريخِه (MELK-0007/0017)، وإخفاؤه يهدم ما بُنيت عليه. */}
        <div className="mt-auto flex items-end justify-between gap-3 border-t border-hair pt-4">
          <div className="min-w-0">
            <p className="font-display text-title leading-none font-bold tabular-nums text-title">
              {formatPrice(listing.price)}
              <span className="ms-1.5 font-ui text-micro font-normal text-muted">
                {listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}
              </span>
            </p>
            <p className="mt-2 text-micro text-faint">
              رقم الإعلان{" "}
              <span className="select-all font-semibold tabular-nums text-muted">
                {listing.reference}
              </span>
            </p>
          </div>

          <a
            href={`/listings/${listing.id}`}
            className="inline-flex min-h-10 shrink-0 items-center border border-edge px-4 text-small font-semibold text-title hover:border-shell hover:bg-shell hover:text-on-dark hover:no-underline"
          >
            التفاصيل
          </a>
        </div>
      </div>
    </article>
  );
}
