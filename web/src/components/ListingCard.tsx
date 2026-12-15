import { attributeOrMissing, formatPrice } from "@/lib/display";

/** ما تعرضه البطاقة. ولا رقمَ تليفون فيها (MELK-0008)، ولا نسبةَ توافق (MELK-0017). */
export type ListingCardView = {
  id: string;
  title: string;
  markaz: string;
  price: number;
  rooms: number | null;
  bathrooms: number | null;
  finishing: string | null;
  floor: string | null;
  verifiedOwner: boolean;
  onMarketLabel: string;
};

export function ListingCard({ listing }: { listing: ListingCardView }) {
  const attributes = [
    `${attributeOrMissing(listing.rooms)} غرف`,
    `${attributeOrMissing(listing.bathrooms)} حمام`,
    attributeOrMissing(listing.finishing),
    attributeOrMissing(listing.floor),
  ].join(" · ");

  return (
    <article className="card">
      <div className="listing__media">صورة العقار</div>
      <div className="listing__body">
        <p className="listing__price">
          {formatPrice(listing.price)} <span>جنيه</span>
        </p>
        <a className="listing__title" href={`/listings/${listing.id}`}>
          {listing.title}
        </a>
        <p className="listing__attrs">{attributes}</p>
        <div className="listing__foot">
          {listing.verifiedOwner ? (
            <span className="badge badge--ok">مالك موثَّق</span>
          ) : null}
          <span className="badge badge--muted">{listing.markaz}</span>
          <span className="badge badge--muted">{listing.onMarketLabel}</span>
        </div>
      </div>
    </article>
  );
}
