"use client";

import { countLabel } from "@/lib/display";
import { useT } from "@/lib/i18n/client";

/**
 * الترتيبُ مفهومٌ ومُعلَن، ولا يدخله اكتمالٌ ولا دفع (MELK-0016 · تذكرة 04).
 * فسببُ الترتيب مكتوبٌ على الشاشة لا مستنتَج.
 */
export function ResultsToolbar({
  count,
  orderLabel,
}: {
  count: number | null;
  orderLabel: string;
}) {
  const { t, locale } = useT();
  return (
    <div className="toolbar">
      <span>
        {count === null
          ? "—"
          : countLabel(count, {
              zero: "لا إعلانات",
              one: "إعلان واحد",
              two: "إعلانان",
              few: "# إعلانات",
              many: "# إعلانا",
              other: "# إعلان",
            }, locale)} ·{" "}
        <span className="toolbar__order">{t(orderLabel)}</span>
      </span>
    </div>
  );
}
