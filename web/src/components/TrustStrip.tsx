import { BoltIcon, ScaleIcon, ShieldIcon, SupportIcon } from "./icons";

const ITEMS = [
  { Icon: ShieldIcon, label: "توثيقُ الملكية\nوضمانُ الحقوق" },
  { Icon: ScaleIcon, label: "معلوماتٌ موثوقة\nوقراراتٌ أفضل" },
  { Icon: SupportIcon, label: "تواصلٌ داخل المنصة\nبلا أرقامٍ معروضة" },
  { Icon: BoltIcon, label: "تجربةُ بحثٍ\nسهلةٌ وسريعة" },
] as const;

export function TrustStrip() {
  return (
    <section className="trust">
      <div className="trust__inner">
        {ITEMS.map(({ Icon, label }) => (
          <div className="trust__item" key={label}>
            <span className="trust__icon">
              <Icon />
            </span>
            <p className="trust__label" style={{ whiteSpace: "pre-line", margin: 0 }}>
              {label}
            </p>
          </div>
        ))}
      </div>
    </section>
  );
}
