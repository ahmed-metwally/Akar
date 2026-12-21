import { CashIcon, HomeIcon, SearchIcon, UserIcon } from "./icons";

/**
 * أبوابُ الرئيسية الثلاثة: باحثٌ، ومالك، ومطوّر.
 *
 * ═══ والباحثُ بابٌ هنا وصندوقُ بحثٍ فوق ═══
 *
 * الفرزُ على أربعة أبوابٍ يضع نقرةً بين الزائر وما جاء له. وأكثرُ الزوّار
 * **باحثون**، وهم أقلُّهم صبراً وأسرعُهم انصرافاً — فصندوقُ البحث يبقى في
 * الرئيسية نفسِها فوق الأبواب، ويمرّ الباحثُ بلا نقرة. والبابُ الرابعُ له
 * موجودٌ لمن يحبّ أن يُفتح له الطريقُ باسمه.
 *
 * ═══ وبابان لا يَعِدان بما ليس خلفهما ═══
 *
 * **وثلاثةُ أبوابٍ لا أربعة.** كان رابعُها «خدماتُ المقاولات»، وقرّر مالكُ
 * المنتج (21 ديسمبر 2026) **إخراجَه من هذه المنصة** إلى منصةٍ مستقلةٍ لاحقاً.
 * فحُذف البابُ وصفحتُه، ولم يُترك «قريباً» يَعِد بما لن يأتي هنا.
 *
 * وقسمُ المطوّرين (MELK-0012) **لم تُبنَ بياناتُه بعد**، فصفحتُه تشرح وتفتح
 * بابَ تسجيل ولا تعرض كتالوجاً مُختلَقاً — وبابٌ يُفتح على وحداتٍ وهمية
 * يُعلّم زائرَه أن ما على المنصة غيرُ حقيقي، وهو أغلى ما تخسره منصةٌ رأسُ
 * مالها الثقة.
 */
const DOORS = [
  {
    href: "/listings",
    title: "باحثٌ عن عقار",
    body: "ابحث في المعروض من ملّاكه مباشرةً، وقارِن، وتابِع تاريخَ السعر على الوحدة نفسِها.",
    cta: "ابدأ البحث",
    icon: <SearchIcon />,
    ready: true,
  },
  {
    href: "/owners",
    title: "مالكُ عقار",
    body: "اعرض وحدتك بنفسك بلا وسيط. المراجعةُ مجانية، والتحصيلُ بعد القبول لا قبله.",
    cta: "اعرض عقارك",
    icon: <HomeIcon size={22} />,
    ready: true,
  },
  {
    href: "/developers",
    title: "مطوّرٌ عقاري",
    body: "اعرض مشاريعك ووحداتها في قسمٍ مستقلٍّ لا يختلط بإعلانات الملّاك.",
    cta: "تعرَّف على القسم",
    icon: <CashIcon />,
    ready: false,
  },
] as const;

export function DoorGrid() {
  return (
    <section className="mt-[26px] mb-2" aria-labelledby="doors-title">
      <h2 className="mb-3.5 text-lg font-bold text-brand" id="doors-title">ادخل من بابك</h2>
      {/* **ثلاثةُ أعمدةٍ لثلاثة أبواب.** كانت أربعةً حين كان بابُ
          المقاولات معها، وبقيت أربعةً بعد حذفه — فظلّ عمودٌ فارغٌ
          يُزيح الأبوابَ عن وسط الصفحة. */}
      <div className="grid grid-cols-3 gap-3.5">
        {DOORS.map((door) => (
          <a
            key={door.href}
            href={door.href}
            data-door={door.href}
            className={[
              "grid content-start gap-2 rounded-2xl border border-hair",
              "bg-surface-sunken px-4 py-[18px] text-ink no-underline",
              "transition-[border-color,transform] duration-[120ms]",
              "hover:border-brand hover:-translate-y-0.5 hover:no-underline",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent",
            ].join(" ")}
          >
            <span className="flex text-accent" aria-hidden="true">{door.icon}</span>
            <span className="flex flex-wrap items-center gap-2">
              <span className="text-[15px] font-bold text-brand">{door.title}</span>
              {/*
                «قريباً» وسمٌ صادقٌ لا زينة: القسمُ مفتوحٌ للقراءة والتسجيل،
                ولا مخزونَ فيه بعد. وإخفاءُ ذلك حتى ينقر الزائرُ أسوأ.
              */}
              {door.ready ? null : <span
                  data-soon
                  className="rounded-full bg-hair px-2 py-0.5 text-[11px] text-muted"
                >
                  قريباً
                </span>}
            </span>
            <span className="text-[13px] leading-[1.7] text-muted">{door.body}</span>
            <span className="text-[13px] font-semibold text-accent underline underline-offset-4">{door.cta}</span>
          </a>
        ))}
      </div>
    </section>
  );
}
