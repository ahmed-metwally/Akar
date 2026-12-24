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
    icon: <SearchIcon size={24} />,
    ready: true,
  },
  {
    href: "/owners",
    title: "مالكُ عقار",
    body: "اعرض وحدتك بنفسك بلا وسيط. المراجعةُ مجانية، والتحصيلُ بعد القبول لا قبله.",
    cta: "اعرض عقارك",
    icon: <HomeIcon size={24} />,
    ready: true,
  },
  {
    href: "/developers",
    title: "مطوّرٌ عقاري",
    body: "اعرض مشاريعك ووحداتها في قسمٍ مستقلٍّ لا يختلط بإعلانات الملّاك.",
    cta: "تعرَّف على القسم",
    icon: <CashIcon size={24} />,
    ready: false,
  },
] as const;

export function DoorGrid() {
  return (
    <section aria-label="ادخل من بابك">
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
              "grid content-start gap-2 rounded-card border border-hair",
              "bg-paper px-5 py-6 text-ink no-underline",
              "transition-[border-color,transform] duration-[120ms]",
              "hover:border-brand hover:no-underline",
              "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
            ].join(" ")}
          >
            <span className="flex size-6 items-center text-brand" aria-hidden="true">{door.icon}</span>
            <span className="flex min-h-7 flex-wrap items-center gap-2">
              <span className="font-display text-body font-bold text-title">{door.title}</span>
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
            <span className="text-small text-muted">{door.body}</span>
            <span className="text-small font-semibold text-brand-deep underline underline-offset-4">{door.cta}</span>
          </a>
        ))}
      </div>
    </section>
  );
}
