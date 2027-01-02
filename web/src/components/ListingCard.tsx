"use client";

import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  unitLabel,
  type Purpose,
} from "@/lib/display";
import { useT } from "@/lib/i18n/client";
import { typeLabel } from "@/lib/listing-view";
import { ClockIcon } from "./icons";
import { FactIcon, TypeIcon } from "./type-icons";
import { CardTools } from "./CardTools";
import { ContactButton } from "./ContactButton";

/**
 * ما تعرضه البطاقة. **ولا رقمَ تليفون فيها** — الموافقةُ نعم/لا، والرقمُ
 * يُكشف على مسارٍ خلف المصادقة (MELK-0008، تذكرة 263). وإرسالُ الرقم في
 * حمولة الفهرس هو بعينه ما رفضه القرار: «عرضُ الرقم للجميع عند النشر».
 *
 * **ولا نسبةَ توافق** (MELK-0017)، **ولا وسمَ تحقّقٍ لكلِّ إعلان**: MELK-0017
 * حذف محورَ الثقة كعمودِ مقارنةٍ وأحلّ محلَّه سطراً ثابتاً على الصفحة. ووسمٌ
 * على بطاقةٍ دون أخرى يُعيد بناء السلّم الذي هُدم.
 *
 * ═══ حقولٌ تنتظر بياناتها ═══
 *
 * `compound` · `developerLogo` · `deliveryLabel` · `plan` كلُّها من شريحة
 * المطوّر، وكيانُ `Development` لم يُبنَ بعد (MELK-0012، تذكرة 260). فهي
 * `null` اليوم، **وما كان `null` لا يُرسم إطاراً فارغاً**: سطرٌ خاوٍ يُقرأ
 * نقصاً في الإعلان لا نقصاً في المنصة.
 */
export type ListingCardView = {
  id: string;
  reference: string;
  title: string;
  /** قيمةُ `property_type` — لأيقونة القسم بجانب العنوان (تذكرة 286). */
  propertyType?: string;
  markaz: string;
  purpose: Purpose;
  price: number;
  rooms: number | null;
  bathrooms: number | null;
  areaSize: number | null;
  areaUnit: string;
  /** معرّفُ الغلاف، أو `null` حين لا صورة. */
  coverPhoto: string | null;
  /** أذِن المالكُ بواتساب. الرقمُ ليس هنا. */
  whatsapp: boolean;
  compound?: string | null;
  developerLogo?: string | null;
  developerName?: string | null;
  deliveryLabel?: string | null;
  plan?: { perPeriod: number; period: string; years: number } | null;
};

/** بطاقةُ إعلان.
 *
 *  **الصورةُ صدرُها والسعرُ يحسم.** كانت الصورةُ شريطاً هادئاً بحجّةٍ مكتوبةٍ
 *  هنا: «السعرُ عنوانُها» (MELK-0017). والحجّةُ صحيحةٌ ونصفُ كاملة: من يقارن
 *  يقارن بالسعر، ومن *يتصفّح* لا يقف على بطاقةٍ بلا صورةٍ فلا يبلغ المقارنة.
 *  ولذلك بقي السعرُ في **كتلةٍ موسومة** لا رقماً بين الشرائط.
 *
 *  **وتملأ ارتفاعَ صفِّها** وكتلةُ السعر تُدفَع إلى أسفلها: بغيرهما يتبع كلُّ
 *  سعرٍ طولَ ما فوقه فيتراقص في الصفِّ الواحد.
 */
export function ListingCard({ listing }: { listing: ListingCardView }) {
  const { t, locale, href: local } = useT();
  const href = local(`/listings/${listing.id}`);
  // العنوانُ مُشتقٌّ بالعربية في `listingTitle`، فيُعاد اشتقاقُه هنا في الإنجليزية.
  const title =
    locale === "en" && listing.propertyType
      ? t("{type} في {markaz}", { type: t(typeLabel(listing.propertyType)), markaz: listing.markaz })
      : listing.title;

  // **الخاصيةُ الغائبةُ تُكتب «غير متوفر» ولا تُحذف** (MELK-0016: الاكتمالُ
  // يُعرض ولا يُرتِّب). والمرجعُ يُسقط ما ينقص، وذلك يُخفي النقصَ بدل إظهاره.
  const chips: { key: string; icon: React.ReactNode; value: string }[] = [
    {
      key: "area",
      icon: <FactIcon fact="area" size={17} />,
      value:
        listing.areaSize === null
          ? t(attributeOrMissing(null))
          : `${formatArea(listing.areaSize)} ${t(unitLabel(listing.areaUnit))}`,
    },
    {
      key: "rooms",
      icon: <FactIcon fact="bedroom" size={17} />,
      value: listing.rooms === null ? t(attributeOrMissing(null)) : String(listing.rooms),
    },
    {
      key: "baths",
      icon: <FactIcon fact="bathroom" size={17} />,
      value:
        listing.bathrooms === null ? t(attributeOrMissing(null)) : String(listing.bathrooms),
    },
  ];
  // التسليمُ من شريحة المطوّر: يظهر حين يوجد، ولا يترك شريطةً خاوية.
  if (listing.deliveryLabel) {
    chips.push({
      key: "delivery",
      icon: <ClockIcon size={14} />,
      value: listing.deliveryLabel,
    });
  }

  return (
    <article className="lcard">
      <div className="lcard__media">
        {listing.coverPhoto === null ? (
          // **إطارٌ معلَنٌ لا صورةٌ مكسورة**: `src` فارغةٌ تطلب الصفحةَ نفسَها
          // من الخادم، وأيقونةُ الكسر تُقرأ عطباً في المنصة لا نقصاً في إعلان.
          <span className="lcard__nophoto">{t("بلا صورة")}</span>
        ) : (
          <img
            className="lcard__photo"
            src={`/api/listings/${listing.id}/photo/${listing.coverPhoto}`}
            alt=""
            loading="lazy"
            decoding="async"
          />
        )}
        <span className="lcard__badge">{t(purposeLabel(listing.purpose))}</span>
        <CardTools
          id={listing.id}
          href={href}
          label={title}
          similarHref={local(`/listings?markaz=${encodeURIComponent(listing.markaz)}`)}
        />
      </div>

      <div className="lcard__body">
        <div className="lcard__head">
          <div className="lcard__names">
            <a className="lcard__title" href={href}>
              {listing.propertyType ? <TypeIcon type={listing.propertyType} size={17} /> : null}
              {title}
            </a>
            {listing.compound ? (
              <p className="lcard__compound">{listing.compound}</p>
            ) : null}
            <p className="lcard__place">{listing.markaz}</p>
          </div>
          {listing.developerLogo ? (
            <img
              className="lcard__dev"
              src={listing.developerLogo}
              alt={listing.developerName ?? ""}
              loading="lazy"
            />
          ) : null}
        </div>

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
              {listing.plan
                ? t("السعر الابتدائي")
                : listing.purpose === "rent"
                  ? t("الإيجار")
                  : t("السعر")}
            </span>
            <strong className="lcard__price-value">
              {formatPrice(listing.price)}
              <span className="lcard__price-unit">
                {/* **«جنيه» لا «جم»**: `check-server-rendered.sh` يُفتّش عن
                    هذه الكلمة بعينها في المُسلَّم، فاختصارُها يُعمي حارساً
                    قائماً على كلِّ جولة. */}
                {listing.purpose === "rent" ? t("جنيه / شهر") : t("جنيه")}
              </span>
            </strong>
          </div>
          {listing.plan ? (
            <p className="lcard__plan">
              {t("ابتداء من {price} جنيه", { price: formatPrice(listing.plan.perPeriod) })}{" "}
              {listing.plan.period}
              {" | "}
              {t("{n} سنوات", { n: listing.plan.years })}
            </p>
          ) : null}
          <p className="lcard__ref">
            {t("رقم الإعلان")} <span className="select-all">{listing.reference}</span>
          </p>
        </div>

        <ContactButton id={listing.id} href={href} whatsapp={listing.whatsapp} />
      </div>
    </article>
  );
}
