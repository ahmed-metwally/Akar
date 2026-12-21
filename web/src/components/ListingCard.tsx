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
    <article className="card relative">
      <div className="flex aspect-16/11 items-center justify-center bg-chip text-[11.5px] text-faint">
        صورة العقار
      </div>
      {/* `end-3` لا `right-3`: الشارةُ على طرف النهاية — يسارٌ في
          العربية، يمينٌ لو قُلبت الواجهةُ يوماً. */}
      <span className="absolute end-3 top-3 rounded-full bg-brand px-3.5 py-1 text-[11.5px] font-bold text-white">{purposeLabel(listing.purpose)}</span>

      <div className="px-4 pt-4 pb-[18px]">
        <a className="mb-3 block text-base font-bold text-brand hover:text-accent-dark hover:no-underline" href={`/listings/${listing.id}`}>
          {listing.title}
        </a>

        {/*
          رقمُ الإعلان: ستُّ خاناتٍ تُقال في التليفون ويُبحث بها. والمعرّفُ
          الطويل في الرابط لا يُملى ولا يُحفظ.
        */}
        <p className="m-0 text-xs text-faint">رقم الإعلان {listing.reference}</p>

        <div className="flex flex-wrap items-center gap-3.5 border-b border-hair pb-3">
          <span className="inline-flex items-center gap-1.5 text-[12.5px] text-muted [&>svg]:shrink-0 [&>svg]:text-faint">
            <PinIcon size={15} />
            {listing.markaz}
          </span>
          <span className="inline-flex items-center gap-1.5 text-[12.5px] text-muted [&>svg]:shrink-0 [&>svg]:text-faint">
            <BedIcon />
            {attributeOrMissing(listing.rooms)} غرف
          </span>
          <span className="inline-flex items-center gap-1.5 text-[12.5px] text-muted [&>svg]:shrink-0 [&>svg]:text-faint">
            <AreaIcon />
            {listing.areaSize === null ? attributeOrMissing(null) : formatArea(listing.areaSize)}{" "}
            {listing.areaUnit}
          </span>
        </div>

        <p className="mt-3 text-[21px] font-bold text-accent-dark">
          {formatPrice(listing.price)}{" "}
          <span className="text-[13px] font-medium">
            {listing.purpose === "rent" ? "جنيه / شهر" : "جنيه"}
          </span>
        </p>
      </div>
    </article>
  );
}
