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
        {count === null ? "—" : `${count} إعلاناً`} ·{" "}
        <span className="toolbar__order">{orderLabel}</span>
      </span>
    </div>
  );
}
