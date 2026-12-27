import { countLabel } from "@/lib/display";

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
  return (
    <div className="toolbar">
      <span>
        {count === null
          ? "—"
          : countLabel(count, {
              zero: "لا إعلانات",
              one: "إعلانٌ واحد",
              two: "إعلانان",
              few: "# إعلانات",
              many: "# إعلاناً",
              other: "# إعلان",
            })} ·{" "}
        <span className="toolbar__order">{orderLabel}</span>
      </span>
    </div>
  );
}
