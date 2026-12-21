import { BuildingIcon, HomeIcon, SearchIcon } from "./icons";

/**
 * الأبوابُ الثلاثة — #157 · MELK-0036 · MELK-0037.
 *
 * **وكانت أربعةً فصارت ثلاثة** (قرارُ مالك المنتج، 21 ديسمبر): خدماتُ المقاولات
 * تنتقل إلى منصةٍ مستقلة.
 *
 * **والمكسبُ بنيويٌّ لا مجردُ تأجيل.** البابُ الرابع كان **السطحَ الوحيد بلا
 * بوّابة** (MELK-0035 §3: لا تحقُّق أصلاً)، وكان يلزمه تمييزٌ على البابِ نفسِه
 * لئلا يلبس مصداقيةَ جانب العقارات بالمجاورة وحدها. وبسقوطه **تسقط الحاجةُ إلى
 * التمييز**: الأبوابُ الثلاثة كلُّها خلف بوّابةِ دليلِ ملكيةٍ يراجعها إنسان،
 * فالمنصةُ سطحٌ واحدٌ بضمانٍ واحد.
 *
 * فلا شارةَ «موثَّق» على أيِّ بابٍ — ليس لأن أحدَها استثناء، بل لأن الضمانَ
 * واحدٌ ولا يُشترى.
 */
export type Door = {
  readonly href: string;
  readonly title: string;
  readonly blurb: string;
  /** سطرٌ يقول حالَ الباب حين لا يكون مفتوحاً بعد، أو حدَّ ضمانِ المنصة فيه. */
  readonly note?: string;
  readonly icon: "home" | "building" | "search";
  /** بابٌ لم تنزل صفحتُه بعد: يُعرض ولا يُفهرَس ولا يَعِد (#138). */
  readonly pending?: boolean;
};

export const DOORS: readonly Door[] = [
  {
    href: "/owner",
    title: "مالك عقار",
    blurb: "اعرض وحدتَك بنفسك، بلا وسيط.",
    note: "النشرُ بعد إثبات الملكية",
    icon: "home",
  },
  {
    href: "/developer",
    title: "مطوّر عقارات",
    blurb: "وحداتُ مشروعِك في سوقٍ أوّليٍّ منفصل.",
    note: "قيد الفتح",
    icon: "building",
    pending: true,
  },
  {
    href: "/listings",
    title: "باحث عن عقار",
    blurb: "ابحث في المعروض بالمركز والسعر والمساحة.",
    icon: "search",
  },
] as const;

const ICONS = {
  home: HomeIcon,
  building: BuildingIcon,
  search: SearchIcon,
} as const;

export function Doors() {
  return (
    <section className="doors" aria-labelledby="doors-title">
      <h2 className="doors__title" id="doors-title">
        من أنت؟
      </h2>
      <p className="doors__lede">اختر بابَك وادخل منه.</p>

      <ul className="doors__grid">
        {DOORS.map((door) => {
          const Icon = ICONS[door.icon];
          return (
            <li className="doors__item" key={door.href}>
              <a
                className={door.pending ? "door door--pending" : "door"}
                href={door.href}
              >
                <span className="door__icon" aria-hidden="true">
                  <Icon size={34} />
                </span>
                <span className="door__title">{door.title}</span>
                <span className="door__blurb">{door.blurb}</span>
                {door.note ? <span className="door__note">{door.note}</span> : null}
              </a>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
