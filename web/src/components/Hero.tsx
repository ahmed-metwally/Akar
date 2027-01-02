"use client";

import type { Purpose } from "@/lib/display";
import { HeroStage } from "./HeroStage";
import { HomeSearch, type SearchPlace } from "./HomeSearch";
import { SealIcon } from "./icons";
import { useT } from "@/lib/i18n/client";

/**
 * الشاشةُ الأولى في الرئيسية (تذكرة 294): صورةٌ بعرض الشاشة وعليها عنوانٌ أبيضُ
 * كبيرٌ وسطرٌ تحته، ثم بطاقةُ البحث البيضاء تطفو على حافّة الصورة السفلى.
 *
 * **والأرقامُ في السطر من البوّابة لا مكتوبة**: «٧٥٨ إعلاناً في ٢٧ محافظة»
 * وعدٌ يُقاس، ورقمٌ ثابتٌ يكذب بعد أول نشر.
 */
export function Hero({
  purpose,
  places,
  listingCount,
  governorateCount,
}: {
  purpose: Purpose;
  places: readonly SearchPlace[];
  listingCount?: number;
  governorateCount: number;
}) {
  const { t } = useT();
  const counts =
    listingCount && governorateCount
      ? t("ابحث وقارن بين {n} إعلان في {g} محافظة — كلها من ملاكها، بلا وسيط.", {
          n: listingCount.toLocaleString("en-US"),
          g: governorateCount,
        })
      : t("ابحث وقارن بين إعلانات من ملاكها — بلا وسيط، وبإثبات ملكية قبل النشر.");

  return (
    <section className="relative bg-paper text-ink">
      <HeroStage>
        <div className="mx-auto w-full max-w-[1180px] px-6 text-start text-on-dark">
          <h1 className="animate-rise font-display text-[clamp(1.75rem,3vw,2.75rem)] font-bold leading-[1.15] text-balance [text-shadow:0_2px_18px_rgb(0_0_0/0.35)]">
            {t("عقارك القادم .. من صاحبه")}
          </h1>
          <p className="mt-4 max-w-[52ch] animate-rise text-[clamp(1rem,1.5vw,1.25rem)] font-medium leading-snug text-on-dark/90 [animation-delay:200ms] [text-shadow:0_1px_10px_rgb(0_0_0/0.35)]">
            {counts}
          </p>
        </div>
      </HeroStage>

      {/* البطاقةُ تطفو على أسفل الصورة: السالبُ يرفعها فوق الحافّة. */}
      <div className="relative z-10 mx-auto -mt-[7.5rem] max-w-[1180px] px-6 pb-12">
        <HomeSearch purpose={purpose} places={places} />

        <p className="mt-6 flex items-center justify-center gap-2 text-center text-small text-muted">
          <span className="text-amber-deep" aria-hidden="true"><SealIcon size={17} /></span>
          {t("كل العقارات المنشورة على مِلْك متحققة بنفس الشرط — فلا وسم تحقق على بطاقة دون أخرى.")}
        </p>
      </div>
    </section>
  );
}
