import { attributeOrMissing, formatPrice, purposeLabel, type Purpose } from "@/lib/display";
import { AreaIcon, BedIcon, PinIcon } from "./icons";

/** ما تعرضه البطاقة. ولا رقمَ تليفون فيها (MELK-0008)، ولا نسبةَ توافق (MELK-0017). */
export type ListingCardView = {
  id: string;
  title: string;
  markaz: string;
  purpose: Purpose;
  price: number;
  rooms: number | null;
  areaSqm: number | null;
  verifiedOwner: boolean;
};

export function ListingCard({ listing }: { listing: ListingCardView }) {
  return (
    <article className="card listing">
      <div className="listing__media">صورة العقار</div>
      <span className="listing__tag">{purposeLabel(listing.purpose)}</span>

      <div className="listing__body">
        <a className="listing__title" href={`/listings/${listing.id}`}>
          {listing.title}
        </a>

        <div className="listing__meta">
          <span className="listing__metaitem">
            <PinIcon size={15} />
            {listing.markaz}
          </span>
          <span className="listing__metaitem">
            <BedIcon />
            {attributeOrMissing(listing.rooms)} غرف
          </span>
          <span className="listing__metaitem">
            <AreaIcon />
            {attributeOrMissing(listing.areaSqm)} م²
          </span>
        </div>

        <p className="listing__price">
          {formatPrice(listing.price)}{" "}
          <span>{listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}</span>
        </p>

        {listing.verifiedOwner ? (
          <div className="listing__badges">
            <span className="badge badge--ok">مالك موثَّق</span>
          </div>
        ) : null}
      </div>
    </article>
  );
}
