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
  const facts = [
    {
      label: "المساحة",
      // **الوحدةُ مع الرقم لا في العنوان**: «م²» جزءٌ من القيمة، وفصلُها
      // يجعل العمودَ أرقاماً عاريةً لا يُعرف جنسُها عند المسح السريع.
      value:
        listing.areaSize === null
          ? attributeOrMissing(null)
          : `${formatArea(listing.areaSize)} ${unitLabel(listing.areaUnit)}`,
    },
    { label: "الغرف", value: attributeOrMissing(listing.rooms) },
  ];

  return (
    <article className="card group flex h-full flex-col transition-colors hover:border-navy-soft">
      <div className="relative flex aspect-[16/9] items-center justify-center border-b border-hair bg-panel">
        <span className="text-micro text-faint">صورة العقار</span>
        <span className="absolute start-3 top-3 rounded-seal bg-navy px-3 py-1 text-micro font-semibold text-on-dark">
          {purposeLabel(listing.purpose)}
        </span>
      </div>

      <div className="flex flex-1 flex-col p-4">
        {/* `tabular-nums` كي تقع خاناتُ الأسعار تحت بعضها في العمود الواحد:
            بغيرها يتذبذب موضعُ الفاصلة فتفقد الشبكةُ قابليةَ المسح. */}
        <p className="font-display text-[1.375rem]/[1.3] font-bold tabular-nums text-title">
          {formatPrice(listing.price)}{" "}
          <span className="text-small font-normal text-muted">
            {listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}
          </span>
        </p>

        <a
          href={`/listings/${listing.id}`}
          className="mt-1.5 text-body text-muted hover:text-title hover:underline"
        >
          {listing.title}
        </a>

        <p className="mt-1 flex items-center gap-1.5 text-small text-muted">
          <PinIcon />
          {listing.markaz}
        </p>

        <dl className="mt-4 grid grid-cols-2 gap-3 border-t border-hair pt-3 text-start">
          {facts.map((fact) => (
            <div key={fact.label} className="text-start">
              <dt className="text-micro text-faint">{fact.label}</dt>
              <dd className="mt-0.5 text-small font-semibold tabular-nums text-ink">
                {fact.value}
              </dd>
            </div>
          ))}
        </dl>

        {/* رقمُ الإعلان يُقال في التليفون، فيُكتب بأرقامٍ مرتَّبةٍ ويُنتقى
            بالنقر المزدوج — لا يختبئ في سطرٍ رماديٍّ صغير. */}
        <p className="mt-auto pt-3 text-micro text-faint">
          رقم الإعلان{" "}
          <span className="select-all font-semibold tabular-nums text-muted">
            {listing.reference}
          </span>
        </p>
      </div>
    </article>
  );
}
