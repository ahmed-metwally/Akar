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
    <section className="doors" aria-labelledby="doors-title">
      <h2 className="doors__title" id="doors-title">ادخل من بابك</h2>
      <div className="doors__grid">
        {DOORS.map((door) => (
          <a key={door.href} className="door" href={door.href}>
            <span className="door__icon" aria-hidden="true">{door.icon}</span>
            <span className="door__head">
              <span className="door__title">{door.title}</span>
              {/*
                «قريباً» وسمٌ صادقٌ لا زينة: القسمُ مفتوحٌ للقراءة والتسجيل،
                ولا مخزونَ فيه بعد. وإخفاءُ ذلك حتى ينقر الزائرُ أسوأ.
              */}
              {door.ready ? null : <span className="door__soon">قريباً</span>}
            </span>
            <span className="door__body">{door.body}</span>
            <span className="door__cta">{door.cta}</span>
          </a>
        ))}
      </div>
    </section>
  );
}
