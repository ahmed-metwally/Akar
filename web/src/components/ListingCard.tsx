import {
  attributeOrMissing,
  formatArea,
  formatPrice,
  purposeLabel,
  type Purpose,
} from "@/lib/display";
import { AreaIcon, BedIcon, PinIcon } from "./icons";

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

export function ListingCard({ listing }: { listing: ListingCardView }) {
  return (
    <article className="card listing">
      <div className="listing__media">صورة العقار</div>
      <span className="listing__tag">{purposeLabel(listing.purpose)}</span>

      <div className="listing__body">
        <a className="listing__title" href={`/listings/${listing.id}`}>
          {listing.title}
        </a>

        {/*
          رقمُ الإعلان: ستُّ خاناتٍ تُقال في التليفون ويُبحث بها. والمعرّفُ
          الطويل في الرابط لا يُملى ولا يُحفظ.
        */}
        <p className="listing__ref">رقم الإعلان {listing.reference}</p>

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
            {listing.areaSize === null ? attributeOrMissing(null) : formatArea(listing.areaSize)}{" "}
            {listing.areaUnit}
          </span>
        </div>

        <p className="listing__price">
          {formatPrice(listing.price)}{" "}
          <span>{listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}</span>
        </p>
      </div>
    </article>
  );
}
