"use client";

import { useT } from "@/lib/i18n/client";
import { ArrowIcon, CashIcon, HomeIcon, SearchIcon } from "./icons";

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
 *
 * ═══ وترتيبُ البطاقة من نموذج مالك المنتج (٢٤ ديسمبر ٢٠٢٦) ═══
 *
 * مربّعُ الأيقونة في جهة البداية أعلى البطاقة، ثم العنوان، ثم الشرح، ثم سطرُ
 * الفعل في الأسفل: **قرصٌ داكنٌ أولاً ثم النصّ** — قِستُ موضعَه في النموذج
 * ولم أقدّره، ورأسُ السهم فيه نحو اليمين كما رسمه.
 *
 * **وعند المرور تنقلب البطاقةُ كلُّها بنفسجيةً داكنة** لا حدَّها وحدَه: الفرقُ
 * يُرى من طرف العين على شبكةٍ من ثلاث، والحدُّ وحدَه لا يُرى. والنصُّ والأيقونةُ
 * والقرصُ تنقلب معها في النَّفَس نفسِه — ولو تأخّر أحدُها لظهرت البطاقةُ
 * مكسورةً نصفَ ثانية.
 */
const DOORS = [
  {
    href: "/listings",
    title: "باحث عن عقار",
    body: "ابحث في المعروض من ملاكه مباشرة، وقارن، وتابع تاريخ السعر على الوحدة نفسها.",
    cta: "ابدأ البحث",
    icon: <SearchIcon size={26} />,
    ready: true,
  },
  {
    href: "/owners",
    title: "مالك عقار",
    body: "اعرض وحدتك بنفسك بلا وسيط. المراجعة مجانية، والتحصيل بعد القبول لا قبله.",
    cta: "اعرض عقارك",
    icon: <HomeIcon size={26} />,
    ready: true,
  },
  {
    href: "/developers",
    title: "مطور عقاري",
    body: "اعرض مشاريعك ووحداتها في قسم مستقل لا يختلط بإعلانات الملاك.",
    cta: "تعرف على القسم",
    icon: <CashIcon size={26} />,
    ready: false,
  },
] as const;

export function DoorGrid() {
  const { t, href } = useT();
  return (
    <section aria-label={t("ادخل من بابك")} className="relative z-10">
      {/* **ثلاثةُ أعمدةٍ لثلاثة أبواب**، وعمودٌ واحدٌ على الضيّق: ثلاثُ بطاقاتٍ
          بعرض الهاتف تصير شريطاً لا يُقرأ. */}
      <ul className="doors__grid grid gap-5 sm:grid-cols-2 md:grid-cols-3">
        {DOORS.map((door, i) => (
          <li key={door.href} className="motion-safe:animate-rise" style={{ animationDelay: `${120 + i * 110}ms` }}>
            <a
              href={href(door.href)}
              data-door={door.href}
              className={[
                "group relative flex h-full flex-col gap-4 overflow-hidden rounded-[18px]",
                "border border-hair/70 bg-paper p-6 no-underline",
                "shadow-[0_18px_44px_-30px_rgb(17_24_39/0.45)]",
                "transition-[transform,background-color,border-color,box-shadow] duration-200 ease-out",
                "hover:-translate-y-1.5 hover:border-brand-deep hover:bg-brand-deep",
                "hover:no-underline hover:shadow-[0_28px_60px_-26px_rgb(67_13_76/0.55)]",
                "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand",
              ].join(" ")}
            >
              {/* قوسٌ باهتٌ في الزاوية السفلى — من النموذج، ويُبقي البطاقةَ من
                  أن تكون مستطيلاً فارغاً. */}
              <span
                aria-hidden="true"
                className="pointer-events-none absolute -bottom-12 -start-12 size-44 rounded-full bg-brand-wash/70 transition-colors duration-200 group-hover:bg-paper/10"
              />

              <span
                aria-hidden="true"
                className="relative grid size-14 place-items-center rounded-[14px] bg-brand-wash text-brand transition-colors duration-200 group-hover:bg-paper/15 group-hover:text-on-dark"
              >
                {door.icon}
              </span>

              <span className="relative flex min-h-8 flex-wrap items-center gap-2">
                <span className="font-display text-[clamp(1.2rem,1.6vw,1.45rem)] font-bold text-brand-deep transition-colors duration-200 group-hover:text-on-dark">
                  {t(door.title)}
                </span>
                {/*
                  «قريباً» وسمٌ صادقٌ لا زينة: القسمُ مفتوحٌ للقراءة والتسجيل،
                  ولا مخزونَ فيه بعد. وإخفاءُ ذلك حتى ينقر الزائرُ أسوأ.
                */}
                {door.ready ? null : (
                  <span
                    data-soon
                    className="rounded-full bg-hair px-2 py-0.5 text-[11px] text-muted transition-colors duration-200 group-hover:bg-paper/20 group-hover:text-on-dark"
                  >
                    {t("قريبا")}
                  </span>
                )}
              </span>

              <span className="relative text-body leading-relaxed text-muted transition-colors duration-200 group-hover:text-on-dark/85">
                {t(door.body)}
              </span>

              {/* `mt-auto` يُسوّي سطرَ الفعل في البطاقات الثلاث مهما اختلف طولُ
                  الشرح — وبغيره يتراقص السطرُ صعوداً وهبوطاً عبر الشبكة. */}
              <span className="relative mt-auto flex items-center gap-3 pt-1">
                <span
                  aria-hidden="true"
                  className="grid size-9 shrink-0 place-items-center rounded-full bg-brand-deep text-on-dark transition-[background-color,color,transform] duration-200 group-hover:translate-x-1 group-hover:bg-on-dark group-hover:text-brand-deep"
                >
                  {/* رأسُ السهم نحو اليمين كما في النموذج، و`ArrowIcon` يرسمه
                      نحو اليسار — فيُقلَب أفقياً هنا لا في الأيقونة، لأنّ بقيةَ
                      الموضع تستعمله على وجهه. */}
                  <span className="rtl:-scale-x-100">
                    <ArrowIcon size={16} />
                  </span>
                </span>
                <span className="font-semibold text-brand-deep underline decoration-brand/40 underline-offset-[6px] transition-colors duration-200 group-hover:text-on-dark group-hover:decoration-on-dark/60">
                  {t(door.cta)}
                </span>
              </span>
            </a>
          </li>
        ))}
      </ul>
    </section>
  );
}
