import type { ListingDetail } from "@/lib/api/listings";
import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  readPurpose,
} from "@/lib/display";
import { finishingLabel, listingTitle, typeLabel, unitLabel } from "@/lib/listing-view";
import { FactIcon, TypeIcon } from "./type-icons";
import { ContactButton } from "./ContactButton";

/**
 * تفاصيلُ الإعلان لوحةً فوق الخريطة (MELK-0056 ⑤ · تذكرة 281).
 *
 * **فوقها لا بدلها**: من يفتح تفاصيلَ إعلانٍ على الخريطة يقارن، والمقارنةُ تحتاج
 * أن يعود إلى الموضع نفسِه بإغلاقٍ واحد. والإغلاقُ رابطٌ لا زرٌّ في جافاسكربت:
 * يعمل قبل التحميل، ويعيد الموضعَ من `?v=`.
 */
export function MapDetailPanel({
  listing,
  closeHref,
}: {
  listing: ListingDetail;
  closeHref: string;
}) {
  const purpose = readPurpose(listing.purpose);
  const page = `/listings/${listing.listing_id}`;
  const photos = listing.photos.slice(0, 5);
  const photo = (id: string) => `/api/listings/${listing.listing_id}/photo/${id}`;

  return (
    <aside className="mapdetail" aria-label={`تفاصيلُ ${listingTitle(listing)}`}>
      <header className="mapdetail__head">
        <h2 className="mapdetail__title">{listingTitle(listing)}</h2>
        <a className="mapdetail__close" href={closeHref} aria-label="إغلاق والعودة إلى الخريطة">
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
          <div className="mapdetail__nophoto">لا صورَ على هذا الإعلان</div>
        )}

        <div className="mapdetail__body">
          <p className="mapdetail__kind">
            <TypeIcon type={listing.property_type} size={16} />
            {typeLabel(listing.property_type)} {purposeLabel(purpose)}
            <span> · {listing.markaz}</span>
          </p>
          <p className="mapdetail__price">
            {formatPrice(Number(listing.price))}{" "}
            <span>{purpose === "rent" ? "جنيه / شهر" : "جنيه"}</span>
          </p>

          <div className="mapdetail__actions">
            {listing.contact_whatsapp ? (
              <ContactButton id={listing.listing_id} href={page} whatsapp />
            ) : (
              <span className="mapdetail__nowa">لا رقمَ واتساب لهذا الإعلان بعد</span>
            )}
            <a className="mapdetail__page" href={page}>
              صفحةُ الإعلان كاملة
            </a>
          </div>

          <dl className="facts mapdetail__facts">
            <div>
              <dt><FactIcon fact="area" />المساحة</dt>
              <dd>{formatArea(listing.area_size)} {unitLabel(listing.area_unit)}</dd>
            </div>
            <div><dt><FactIcon fact="bedroom" />غرف النوم</dt><dd>{attributeOrMissing(listing.attributes?.rooms ?? null)}</dd></div>
            <div>
              <dt><FactIcon fact="bathroom" />الحمامات</dt>
              <dd>{attributeOrMissing(listing.attributes?.bathrooms ?? null)}</dd>
            </div>
            <div>
              <dt><FactIcon fact="finishing" />التشطيب</dt>
              <dd>{attributeOrMissing(finishingLabel(listing.attributes?.finishing))}</dd>
            </div>
            <div>
              <dt><FactIcon fact="floor" />الطابق</dt>
              <dd>{attributeOrMissing(listing.attributes?.floor ?? null)}</dd>
            </div>
            <div><dt>رقم الإعلان</dt><dd>{listing.reference}</dd></div>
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
export function MapLoginGate({
  listing,
  next,
  closeHref,
}: {
  listing: ListingDetail | null;
  next: string;
  closeHref: string;
}) {
  const q = `?next=${encodeURIComponent(next)}`;
  return (
    <div className="mapgate" role="dialog" aria-modal="true" aria-labelledby="mapgate-title">
      <div className="mapgate__card">
        <a className="mapdetail__close mapgate__close" href={closeHref} aria-label="رجوعٌ إلى الخريطة">
          ×
        </a>
        <h2 id="mapgate-title" className="mapgate__title">سجّل دخولك لترى التفاصيل</h2>
        {listing ? (
          <p className="mapgate__what">
            {listingTitle(listing)} · <strong>{formatPrice(Number(listing.price))} جنيه</strong>
          </p>
        ) : null}
        <p className="mapgate__why">
          التصفّحُ مفتوحٌ للجميع. وتفاصيلُ العقار والتواصلُ مع مالكه على واتساب للمسجَّلين —
          حسابٌ واحدٌ بالبريد، ثم تعود إلى هذا الإعلان نفسِه.
        </p>
        <div className="mapgate__actions">
          <a className="mapgate__primary" href={`/register${q}`}>حسابٌ جديد</a>
          <a className="mapgate__secondary" href={`/login${q}`}>لديّ حساب — دخول</a>
        </div>
      </div>
    </div>
  );
}
