import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { PriceHistory } from "@/components/PriceHistory";
import { AppShell } from "@/components/AppShell";
import { getListing } from "@/lib/api/listings";
import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  countLabel,
  readPurpose,
} from "@/lib/display";
import { listingTitle, typeLabel, unitLabel } from "@/lib/listing-view";
import { btnClass } from "@/components/Btn";

type Props = { params: Promise<{ listingId: string }> };

/**
 * عنوانُ الصفحة ووصفُها يُبنيان من البيانات نفسها.
 *
 * **واللينكُ قناةُ الاكتساب** (MELK-0029): صفحةٌ تُلصق في محادثةٍ بلا عنوانٍ
 * ولا وصفٍ تظهر رابطاً عارياً، فلا يُفتح. فالوصفُ يحمل ما يقرّر به القارئُ
 * الفتح: النوعُ والمركزُ والسعرُ والمساحة — ولا رقمَ تليفون (MELK-0008).
 */
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const listing = await getListing((await params).listingId);
  if (!listing) return { title: "إعلانٌ غيرُ متاح — مِلْك" };

  const title = `${listingTitle(listing)} — ${formatPrice(Number(listing.price))} جنيه`;
  const description =
    `${typeLabel(listing.property_type)} ${purposeLabel(
      listing.purpose === "rent" ? "rent" : "sale",
    )} في ${listing.markaz}، ` +
    `${formatArea(listing.area_size)} ${unitLabel(listing.area_unit)}، ` +
    `${attributeOrMissing(listing.attributes?.rooms ?? null)} غرف. ` +
    "على مِلْك — من المالك مباشرةً، بلا وسيط.";

  return {
    title,
    description,
    alternates: { canonical: `/listings/${listing.listing_id}` },
    openGraph: { title, description, type: "article" },
  };
}

export default async function ListingPage({ params }: Props) {
  const listing = await getListing((await params).listingId);
  // وغيرُ المنشور لا يُفرَّق عن غير الموجود: الفرقُ نفسُه معلومة.
  if (!listing) notFound();

  const purpose = readPurpose(listing.purpose);
  const rooms = listing.attributes?.rooms ?? null;
  const baths = listing.attributes?.bathrooms ?? null;

  return (
    <AppShell
      current="/listings"
      crumb={listingTitle(listing)}
    >
      <article className="detail">
        <header className="detail__head">
          <span className="listing__tag listing__tag--inline">
            {purposeLabel(purpose)}
          </span>
          <h1 className="detail__title">{listingTitle(listing)}</h1>
          {/* ما يُقال في التليفون ويُلصَق في صندوق البحث. */}
          <p className="detail__ref">رقم الإعلان {listing.reference}</p>
          <p className="detail__price">
            {formatPrice(Number(listing.price))}{" "}
            <span>{purpose === "rent" ? "جنيه / شهر" : "جنيه"}</span>
          </p>
        </header>

        <div className="detail__media" aria-hidden={listing.photos.length === 0}>
          {listing.photos.length === 0
            ? "لا صورَ على هذا الإعلان"
            : `${listing.photos.length} صورة`}
        </div>

        <section className="detail__block">
          <h2 className="detail__h2">الخصائص</h2>
          <dl className="facts">
            <div><dt>المركز</dt><dd>{listing.markaz}</dd></div>
            <div><dt>النوع</dt><dd>{typeLabel(listing.property_type)}</dd></div>
            <div>
              <dt>المساحة</dt>
              <dd>{formatArea(listing.area_size)} {unitLabel(listing.area_unit)}</dd>
            </div>
            <div><dt>الغرف</dt><dd>{attributeOrMissing(rooms)}</dd></div>
            <div><dt>الحمامات</dt><dd>{attributeOrMissing(baths)}</dd></div>
            <div>
              <dt>التشطيب</dt>
              <dd>{attributeOrMissing(listing.attributes?.finishing ?? null)}</dd>
            </div>
            <div>
              <dt>الطابق</dt>
              <dd>{attributeOrMissing(listing.attributes?.floor ?? null)}</dd>
            </div>
          </dl>
          {/* الاكتمالُ يُعرض ولا يُرتِّب (MELK-0016 §4). */}
          <p className="section__hint">
            ما لم يذكره المالك يُكتب «غير متوفر»، ولا يتغيّر به ترتيبُ النتائج.
          </p>
        </section>

        <PriceHistory points={listing.price_history} />

        <section className="detail__block">
          <h2 className="detail__h2">الموقع</h2>
          <p className="detail__body">
            {countLabel(listing.approx_radius_m, {
              zero: "داخل دائرةٍ حول",
              one: "داخل دائرةٍ نصفُ قطرها مترٌ واحد حول",
              two: "داخل دائرةٍ نصفُ قطرها مِتران حول",
              few: "داخل دائرةٍ نصفُ قطرها # أمتار حول",
              many: "داخل دائرةٍ نصفُ قطرها # متراً حول",
              other: "داخل دائرةٍ نصفُ قطرها # متر حول",
            })}{" "}
            {listing.markaz}. وموضعُ المبنى بالضبط لا يُعرض قبل أن يوافق المالك
            على طلبٍ بعينه.
          </p>
        </section>

        <section className="detail__block">
          <h2 className="detail__h2">التواصل</h2>
          <p className="detail__body">
            المراسلةُ داخل المنصة، ولا يُعرض رقمُ تليفونٍ على أي صفحة.
          </p>
          <a className={btnClass()} href="/account">
            راسِل المالك
          </a>
        </section>
      </article>
    </AppShell>
  );
}
