import type { ListingDetail } from "@/lib/api/listings";
import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  readPurpose,
} from "@/lib/display";
import { finishingLabel, typeLabel, unitLabel } from "@/lib/listing-view";
import { FactIcon, TypeIcon } from "./type-icons";
import { ContactButton } from "./ContactButton";
import { getT } from "@/lib/i18n/server";
import { localHref } from "@/lib/i18n/locale";

/**
 * تفاصيلُ الإعلان لوحةً فوق الخريطة (MELK-0056 ⑤ · تذكرة 281).
 *
 * **فوقها لا بدلها**: من يفتح تفاصيلَ إعلانٍ على الخريطة يقارن، والمقارنةُ تحتاج
 * أن يعود إلى الموضع نفسِه بإغلاقٍ واحد. والإغلاقُ رابطٌ لا زرٌّ في جافاسكربت:
 * يعمل قبل التحميل، ويعيد الموضعَ من `?v=`.
 */
export async function MapDetailPanel({
  listing,
  closeHref,
}: {
  listing: ListingDetail;
  closeHref: string;
}) {
  const { t, locale } = await getT();
  const purpose = readPurpose(listing.purpose);
  const page = localHref(locale, `/listings/${listing.listing_id}`);
  // العنوانُ «شقة في بلبيس» يُبنى في `listing-view` بالعربية — فيُعاد بناؤه هنا بلغة الصفحة.
  const title = t("{type} في {markaz}", { type: t(typeLabel(listing.property_type)), markaz: listing.markaz });
  const photos = listing.photos.slice(0, 5);
  const photo = (id: string) => `/api/listings/${listing.listing_id}/photo/${id}`;

  return (
    <aside className="mapdetail" aria-label={t("تفاصيل {title}", { title })}>
      <header className="mapdetail__head">
        <h2 className="mapdetail__title">{title}</h2>
        <a className="mapdetail__close" href={closeHref} aria-label={t("إغلاق والعودة إلى الخريطة")}>
          ×
        </a>
      </header>

      <div className="mapdetail__scroll">
        {photos.length ? (
          <div className={`mapdetail__gallery mapdetail__gallery--${Math.min(photos.length, 5)}`}>
            {photos.map((id, i) => (
              // eslint-disable-next-line @next/next/no-img-element
              <img key={id} src={photo(id)} alt="" loading={i === 0 ? "eager" : "lazy"} />
            ))}
          </div>
        ) : (
          <div className="mapdetail__nophoto">{t("لا صور على هذا الإعلان")}</div>
        )}

        <div className="mapdetail__body">
          <p className="mapdetail__kind">
            <TypeIcon type={listing.property_type} size={16} />
            {t(typeLabel(listing.property_type))} {t(purposeLabel(purpose)).toLowerCase()}
            <span> · {listing.markaz}</span>
          </p>
          <p className="mapdetail__price">
            {formatPrice(Number(listing.price))}{" "}
            <span>{t(purpose === "rent" ? "جنيه / شهر" : "جنيه")}</span>
          </p>

          <div className="mapdetail__actions">
            {listing.contact_whatsapp ? (
              <ContactButton id={listing.listing_id} href={page} whatsapp />
            ) : (
              <span className="mapdetail__nowa">{t("لا رقم واتساب لهذا الإعلان بعد")}</span>
            )}
            <a className="mapdetail__page" href={page}>
              {t("صفحة الإعلان كاملة")}
            </a>
          </div>

          <dl className="facts mapdetail__facts">
            <div>
              <dt><FactIcon fact="area" />{t("المساحة")}</dt>
              <dd>{formatArea(listing.area_size)} {t(unitLabel(listing.area_unit))}</dd>
            </div>
            <div><dt><FactIcon fact="bedroom" />{t("غرف النوم")}</dt><dd>{t(attributeOrMissing(listing.attributes?.rooms ?? null))}</dd></div>
            <div>
              <dt><FactIcon fact="bathroom" />{t("الحمامات")}</dt>
              <dd>{t(attributeOrMissing(listing.attributes?.bathrooms ?? null))}</dd>
            </div>
            <div>
              <dt><FactIcon fact="finishing" />{t("التشطيب")}</dt>
              <dd>{t(attributeOrMissing(finishingLabel(listing.attributes?.finishing)))}</dd>
            </div>
            <div>
              <dt><FactIcon fact="floor" />{t("الطابق")}</dt>
              <dd>{t(attributeOrMissing(listing.attributes?.floor ?? null))}</dd>
            </div>
            <div><dt>{t("رقم الإعلان")}</dt><dd>{listing.reference}</dd></div>
          </dl>
        </div>
      </div>
    </aside>
  );
}

/**
 * شاشةُ الدخول فوق الخريطة: لمن نقر التفاصيلَ ولم يدخل (MELK-0056 ⑤).
 *
 * **ويُعرض ما نقر عليه**: عنوانُه وسعرُه — ليعرف أن الدخولَ يفتح هذا الإعلانَ بعينه،
 * لا صفحةً عامة. **والدخولُ يعيده إليه** (`next`) بموضعه على الخريطة.
 *
 * **وهي واجهةٌ لا حماية**: التفاصيلُ نفسُها عامةٌ في صفحة الإعلان (البند ⑥)،
 * والرقمُ وحدَه خلف المصادقة في البوّابة.
 */
export async function MapLoginGate({
  listing,
  next,
  closeHref,
}: {
  listing: ListingDetail | null;
  next: string;
  closeHref: string;
}) {
  const { t, locale } = await getT();
  const q = `?next=${encodeURIComponent(next)}`;
  const title = listing
    ? t("{type} في {markaz}", { type: t(typeLabel(listing.property_type)), markaz: listing.markaz })
    : "";
  return (
    <div className="mapgate" role="dialog" aria-modal="true" aria-labelledby="mapgate-title">
      <div className="mapgate__card">
        <a className="mapdetail__close mapgate__close" href={closeHref} aria-label={t("رجوع إلى الخريطة")}>
          ×
        </a>
        <h2 id="mapgate-title" className="mapgate__title">{t("سجل دخولك لترى التفاصيل")}</h2>
        {listing ? (
          <p className="mapgate__what">
            {title} · <strong>{formatPrice(Number(listing.price))} {t("جنيه")}</strong>
          </p>
        ) : null}
        <p className="mapgate__why">
          {t("التصفح مفتوح للجميع. وتفاصيل العقار والتواصل مع مالكه على واتساب للمسجلين — حساب واحد بالبريد، ثم تعود إلى هذا الإعلان نفسه.")}
        </p>
        <div className="mapgate__actions">
          <a className="mapgate__primary" href={localHref(locale, `/register${q}`)}>{t("حساب جديد")}</a>
          <a className="mapgate__secondary" href={localHref(locale, `/login${q}`)}>{t("لدي حساب — دخول")}</a>
        </div>
      </div>
    </div>
  );
}
