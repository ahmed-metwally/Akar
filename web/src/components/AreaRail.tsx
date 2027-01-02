"use client";

import type { AreaCount } from "@/lib/api/areas";
import { countLabel } from "@/lib/display";
import { useT } from "@/lib/i18n/client";

/**
 * شبكةُ المناطق بعددِ ما عليها.
 *
 * **والعددُ محسوبٌ لا مكتوب** (`areas/with-listings`): شبكةٌ تَعِد بمخزونٍ لا
 * يوجد تُفقد الثقةَ من أول نقرة. ولذلك **تسقط العقدةُ التي لا إعلانَ عليها**
 * بدل أن تُعرض بصفر — بابٌ يقود إلى صفحةٍ خاوية أسوأُ من بابٍ غيرِ معروض.
 *
 * **ولا صورَ للمناطق**: المرجعُ يضع صورةً لكلِّ منطقة، وهي صورٌ لا نملكها —
 * وصورةٌ عامّةٌ من الإنترنت تَعِد بما ليس في الإعلان. فالاسمُ والعددُ وحدهما،
 * وهما ما يُقارَن به فعلاً.
 */
export function AreaRail({ areas, limit = 8 }: { areas: readonly AreaCount[]; limit?: number }) {
  const shown = areas
    .filter((a) => (a.listing_count ?? 0) > 0)
    .sort((a, b) => (b.listing_count ?? 0) - (a.listing_count ?? 0))
    .slice(0, limit);

  const { locale, href } = useT();
  if (!shown.length) return null;

  return (
    <ul className="arearail">
      {shown.map((area) => (
        <li key={area.id}>
          <a className="arearail__card" href={href(`/listings?area_id=${encodeURIComponent(area.id)}`)}>
            <span className="arearail__name">{locale === "en" ? area.name_en || area.name_ar : area.name_ar}</span>
            <span className="arearail__count">
              {countLabel(area.listing_count ?? 0, {
                zero: "لا عقارات",
                one: "عقار واحد",
                two: "عقاران",
                few: "# عقارات",
                many: "# عقارا",
                other: "# عقار",
              }, locale)}
            </span>
          </a>
        </li>
      ))}
    </ul>
  );
}
