import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  unitLabel,
  type Purpose,
} from "@/lib/display";
import { AreaIcon, BedIcon, PinIcon, ScaleIcon, TagIcon } from "./icons";
import { ShareButton } from "./ShareButton";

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
  bathrooms: number | null;
  finishing: string | null;
  areaSize: number | null;
  areaUnit: string;
  /** معرّفُ الغلاف، أو `null` حين لا صورة. العنوانُ يُبنى منه في الويب. */
  coverPhoto: string | null;
};

/** بطاقةُ إعلان.
 *
 *  ═══ الصورةُ صارت صدرَ البطاقة ═══
 *
 *  كانت شريطاً هادئاً بحجّةٍ مكتوبةٍ هنا: «السعرُ عنوانُها لا الصورة»، لأن
 *  المنتجَ قائمٌ على المقارنة (MELK-0017) والعينُ تقارن بالسعر. **والحجّةُ
 *  كانت صحيحةً ونصفَ كاملة**: من يقارن يقارن بالسعر، ومن *يتصفّح* لا يقف على
 *  بطاقةٍ بلا صورةٍ أصلاً فلا يبلغ المقارنة. فالصورةُ تفتح والسعرُ يحسم —
 *  ولذلك بقي السعرُ في **كتلةٍ موسومةٍ** أسفل البطاقة لا رقماً بين الشرائط.
 *
 *  **والشرائطُ محلَّ الجدول المصغَّر** (قرارُ مالك المنتج، ٢٩ ديسمبر). وكان
 *  الجدولُ معلَّلاً بأن الشبكةَ تُقرأ رأسياً بعناوينَ ثابتة — **والشريطةُ تحمل
 *  وحدتَها معها** («١٢١ م²» · «٢ غرف»)، فالقيمةُ لا تُقرأ بلا اسمها ولو تنقّل
 *  موضعُها. وهذا ما يحفظ أكثرَ ما كان الجدولُ يحفظه.
 *
 *  **ولا زرَّ حفظٍ (قلب)**: `/saved` تقول صراحةً إن الحفظَ قيدُ الإعداد (تذكرة
 *  13)، وقلبٌ لا يحفظ ادّعاءٌ تنفيه الصفحةُ التي يقود إليها.
 *
 *  **وتملأ ارتفاعَ صفِّها** (`h-full`) وكتلةُ السعر تُدفَع إلى أسفلها
 *  (`mt-auto`): بغيرهما يتبع كلُّ سعرٍ طولَ ما فوقه فيتراقص في الصفِّ الواحد.
 */
export function ListingCard({ listing }: { listing: ListingCardView }) {
  // **الخاصيةُ الغائبةُ تُكتب «غير متوفر» ولا تُحذف** (MELK-0016: الاكتمالُ
  // يُعرض ولا يُرتِّب). والمرجعُ يُسقط ما ينقص، وذلك يُخفي النقصَ بدل إظهاره.
  const chips = [
    {
      key: "area",
      icon: <AreaIcon size={14} />,
      value:
        listing.areaSize === null
          ? attributeOrMissing(null)
          : `${formatArea(listing.areaSize)} ${unitLabel(listing.areaUnit)}`,
    },
    {
      key: "rooms",
      icon: <BedIcon size={14} />,
      value:
        listing.rooms === null ? attributeOrMissing(null) : `${listing.rooms} غرف`,
    },
    {
      key: "baths",
      icon: <ScaleIcon size={14} />,
      value:
        listing.bathrooms === null
          ? attributeOrMissing(null)
          : `${listing.bathrooms} حمام`,
    },
    {
      key: "finishing",
      icon: <TagIcon size={14} />,
      value: attributeOrMissing(listing.finishing),
    },
  ];

  const href = `/listings/${listing.id}`;

  return (
    <article className="lcard group">
      <div className="lcard__media">
        {listing.coverPhoto === null ? (
          // **إطارٌ معلَنٌ لا صورةٌ مكسورة**: `src` فارغةٌ تطلب الصفحةَ نفسَها
          // من الخادم، وأيقونةُ الكسر تُقرأ عطباً في المنصة لا نقصاً في إعلان.
          <span className="lcard__nophoto">بلا صورة</span>
        ) : (
          <img
            className="lcard__photo"
            src={`/api/listings/${listing.id}/photo/${listing.coverPhoto}`}
            alt=""
            loading="lazy"
            decoding="async"
          />
        )}
        <span className="lcard__badge">{purposeLabel(listing.purpose)}</span>
        <ShareButton href={href} label={listing.title} />
      </div>

      <div className="lcard__body">
        <a className="lcard__title" href={href}>
          {listing.title}
        </a>
        <p className="lcard__place">
          <PinIcon size={13} />
          {listing.markaz}
        </p>

        <ul className="lcard__chips">
          {chips.map((chip) => (
            <li className="lcard__chip" key={chip.key}>
              {chip.icon}
              <span>{chip.value}</span>
            </li>
          ))}
        </ul>

        {/* ═══ كتلةُ السعر ═══

            المرجعُ يضع هنا «اسأل عن السعر». ولا يُنقل: مِلْك قائمةٌ على عرض
            السعر وتاريخِه (MELK-0007/0017)، وإخفاؤه يهدم ما بُنيت عليه. */}
        <div className="lcard__price">
          <div className="lcard__price-head">
            <span className="lcard__price-label">
              {listing.purpose === "rent" ? "الإيجار" : "السعر"}
            </span>
            <strong className="lcard__price-value">
              {formatPrice(listing.price)}
              <span className="lcard__price-unit">
                {listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}
              </span>
            </strong>
          </div>
          <p className="lcard__ref">
            رقم الإعلان <span className="select-all">{listing.reference}</span>
          </p>
        </div>

        <a className="lcard__cta" href={href}>
          التفاصيل
        </a>
      </div>
    </article>
  );
}
