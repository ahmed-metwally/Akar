import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { ContactButton } from "@/components/ContactButton";
import { PriceHistory } from "@/components/PriceHistory";
import { AppShell } from "@/components/AppShell";
import { lookupListing } from "@/lib/api/listings";
import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  countLabel,
  readPurpose,
} from "@/lib/display";
import { finishingLabel, listingTitle, typeLabel, unitLabel } from "@/lib/listing-view";
import { FactIcon, TypeIcon } from "@/components/type-icons";
import { btnClass } from "@/components/Btn";
import { Band } from "@/components/Band";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { UtilityBar } from "@/components/UtilityBar";

type Props = { params: Promise<{ listingId: string }> };

/**
 * عنوانُ الصفحة ووصفُها يُبنيان من البيانات نفسها.
 *
 * **واللينكُ قناةُ الاكتساب** (MELK-0029): صفحةٌ تُلصق في محادثةٍ بلا عنوانٍ
 * ولا وصفٍ تظهر رابطاً عارياً، فلا يُفتح. فالوصفُ يحمل ما يقرّر به القارئُ
 * الفتح: النوعُ والمركزُ والسعرُ والمساحة — ولا رقمَ تليفون (MELK-0008).
 */
export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const found = await lookupListing((await params).listingId);
  // **صفحةُ الانقطاع لا تُفهرَس.** هي تُجيب 200 عمداً كي لا يُسقِط الزاحفُ
  // الرابطَ من فهرسه، فلو فُهرِست بهذا الجواب حلّ نصُّ الانقطاع محلَّ الإعلان
  // في نتائج البحث — وهو أسوأُ من إسقاطه.
  if (found.state !== "found") {
    return {
      title: "إعلانٌ غيرُ متاح — مِلْك",
      robots: { index: false, follow: true },
    };
  }
  const listing = found.listing;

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
    // **صورةُ المعاينة معلَنةٌ لا مفترَضة**: `public/og.png` كانت موجودةً
    // والفحصُ يطلب `og:image`، ولا شيءَ يُعلنها — فكان الفحصُ أحمرَ وصفحةُ
    // الإعلان تُشارَك في واتساب بمربّعٍ فارغ.
    openGraph: { title, description, type: "article", images: ["/og.png"] },
  };
}

export default async function ListingPage({ params }: Props) {
  const found = await lookupListing((await params).listingId);

  // **انقطاعُ البوّابة ليس غياباً.** رابطُ إعلانٍ حيٍّ يُجيب 404 في انقطاعٍ
  // عابر يُسقطه الزاحفُ من فهرسه ولا يعود إلا بزحفٍ آخرَ قد يتأخّر أسابيع —
  // وهو الأصلُ الذي لأجله اختير الويبُ أولاً (MELK-0029 §٢). فالمطلوبُ 200
  // وحالةُ انقطاعٍ مفهومة.
  if (found.state === "down") {
    return (
      <>
        <UtilityBar />
        <TopBar current="/listings" />
        <Band tone="light">
          <div className="mx-auto max-w-[60ch] text-center">
            <h1 className="font-display text-display text-title">
              تعذّر عرضُ هذا الإعلان
            </h1>
            <p className="mt-4 text-body text-muted">
              الخدمةُ لا تستجيب الآن. الإعلانُ لم يُحذف، والرابطُ صحيح — أعِد
              المحاولةَ بعد قليل.
            </p>
            <div className="mt-8">
              <a className={btnClass("outline")} href="/listings">
                تصفَّح باقي الإعلانات
              </a>
            </div>
          </div>
        </Band>
        <SiteFooter />
      </>
    );
  }

  // وغيرُ المنشور لا يُفرَّق عن غير الموجود: الفرقُ نفسُه معلومة.
  if (found.state === "missing") notFound();
  const listing = found.listing;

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
            <div>
              <dt><TypeIcon type={listing.property_type} size={16} />النوع</dt>
              <dd>{typeLabel(listing.property_type)}</dd>
            </div>
            <div>
              <dt><FactIcon fact="area" />المساحة</dt>
              <dd>{formatArea(listing.area_size)} {unitLabel(listing.area_unit)}</dd>
            </div>
            <div><dt><FactIcon fact="bedroom" />غرف النوم</dt><dd>{attributeOrMissing(rooms)}</dd></div>
            <div><dt><FactIcon fact="bathroom" />الحمامات</dt><dd>{attributeOrMissing(baths)}</dd></div>
            <div>
              <dt><FactIcon fact="finishing" />التشطيب</dt>
              <dd>{attributeOrMissing(finishingLabel(listing.attributes?.finishing))}</dd>
            </div>
            <div>
              <dt><FactIcon fact="floor" />الطابق</dt>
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
            {listing.markaz}
            {listing.location
              ? " — والدبوسُ على الخريطة موضعُ العقار نفسُه."
              : " — ولا موضعَ مسجَّلٌ لهذا العقار على الخريطة."}
          </p>
        </section>

        <section className="detail__block">
          <h2 className="detail__h2">التواصل</h2>
          {/* **واتساب لكلِّ باحثٍ مسجَّل** (MELK-0056 ①–②): الزرُّ ظاهرٌ للجميع، والرقمُ
              لا يُرسَل مع الصفحة — يُكشف عند النقر لمن دخل، ومن لم يدخل يُطلب منه ثم يعود. */}
          <p className="detail__body">
            {listing.contact_whatsapp
              ? "تواصلْ مع المالك على واتساب أو بالاتصال مباشرةً — الرقمُ يظهر للمسجَّلين."
              : "لم يُضِف المالكُ رقمَ واتساب لهذا الإعلان بعد."}
          </p>
          {listing.contact_whatsapp ? (
            <div className="detail__contact">
              <ContactButton id={listing.listing_id} href={`/listings/${listing.listing_id}`} whatsapp />
            </div>
          ) : null}
        </section>
      </article>
    </AppShell>
  );
}
