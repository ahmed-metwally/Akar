import { BuildingIcon, HomeIcon, SearchIcon, ToolsIcon } from "./icons";

/**
 * الأبوابُ الأربعة — #157 · MELK-0037.
 *
 * **والبابُ الرابع ليس كالثلاثة، والتمييزُ عليه لا في صفحةٍ داخلية.** ثلاثةٌ خلف
 * بوّابةِ دليلِ ملكية، والمهنيّون **بلا بوّابةٍ أصلاً** (MELK-0035 §3). فأربعةُ
 * أبوابٍ بوزنٍ بصريٍّ واحدٍ تقول ضمناً إن الأربعةَ سواءٌ في ضمان المنصة — وهي
 * ليست، ومصداقيةُ المنصة كلُّها مبنيةٌ على أن النشرَ لا يمرّ إلا ببوّابةِ دليل.
 *
 * فيحمل بابُ المهنيين سطراً يقول إن محتواه **مُقَرٌّ من أصحابه** — ولا شارةَ ولا
 * كلمةَ «موثَّق» ولا ما يُفهم منه اعتمادُ المنصة.
 */
export type Door = {
  readonly href: string;
  readonly title: string;
  readonly blurb: string;
  /** سطرٌ يقول حالَ الباب حين لا يكون مفتوحاً بعد، أو حدَّ ضمانِ المنصة فيه. */
  readonly note?: string;
  readonly icon: "home" | "building" | "search" | "tools";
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
  {
    href: "/pros",
    title: "خدمات المقاولات",
    blurb: "بناء وتشطيبات وديكور وواجهات — يعرض أصحابُها أعمالَهم.",
    // **نصُّ MELK-0035 §3 في الواجهة لا في وثيقةٍ داخلية.**
    note: "ملفّاتٌ مُقَرَّةٌ من أصحابها، لا تُراجعها المنصة",
    icon: "tools",
  },
] as const;

const ICONS = {
  home: HomeIcon,
  building: BuildingIcon,
  search: SearchIcon,
  tools: ToolsIcon,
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
