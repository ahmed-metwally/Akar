"use client";

import { useT } from "@/lib/i18n/client";
import { AreaIcon, BoltIcon, ChevronIcon, ScaleIcon } from "./icons";

/**
 * مدخلُ **MELK Intelligence** — منتجٌ مستقلٌّ داخل المنصة لا قسمٌ في صفحة.
 *
 * ═══ ولمَ شريطٌ قائمٌ بذاته فوق الذيل ═══
 *
 * قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦): هذه المساحةُ من أقوى عناصر الرئيسية، لا
 * ذيلاً. وحجّتُه أنّ **التحليلَ هو ما يفرّق مِلْك عن مواقع الإعلانات**: الإعلانُ
 * سلعةٌ يبيعها الجميع، والسؤالُ «هل السعرُ عادل؟» لا يجيبه أحدٌ في مصر.
 *
 * فالشريطُ يقف على أرضيةٍ خاصّةٍ به، ويحمل اسمَ المنتج وبرهانَه وباباً إليه —
 * ولا يُدفن بين أقسامٍ أخرى ولا يُلحق بالذيل.
 *
 * ═══ والبابُ يُفتح على صفحةٍ تقول الحقيقة ═══
 *
 * `/intelligence` تشرح المنتجَ وتعرض شكلَه موسوماً بأنه نموذج، وتقول صراحةً إنه
 * لم يُبنَ بعد. وزرٌّ يَعِد بما ليس خلفه أسوأُ من غياب الزرّ — والفرقُ أنّ
 * الصفحةَ خلفه **حقيقية**: تشرح، وتُري الشكل، وتفتح بابَ تسجيل اهتمام.
 */
const CLAIMS = [
  { icon: <BoltIcon size={26} />, t: "تنبؤات بالأسعار", b: "اتجاهات متوقعة، مفصولة عن المرصود" },
  { icon: <AreaIcon size={26} />, t: "تحليل جغرافي", b: "مقارنة المراكز والأحياء" },
  { icon: <ScaleIcon size={26} />, t: "مؤشرات استثمارية", b: "مبنية على البيانات لا على الرأي" },
] as const;

export function IntelBand() {
  const { t, href } = useT();
  return (
    <section
      aria-label={t("ذكاء السوق العقاري")}
      className="relative w-full overflow-hidden bg-brand-wash"
    >
      {/* قوسٌ بنفسجيٌّ باهتٌ يقطع الأرضية — من النموذج. */}
      <span
        aria-hidden="true"
        className="pointer-events-none absolute -top-1/2 start-[-10%] hidden h-[200%] w-[70%] rounded-[50%] bg-paper/70 lg:block"
      />

      <div className="relative mx-auto grid max-w-[1180px] items-center gap-8 px-6 py-12 lg:grid-cols-[1.15fr_1fr] lg:py-14">
        {/* الرسمُ في جهة النهاية كما في النموذج، ويسبق النصَّ على الضيّق:
            صورةٌ بهذه القوّة تُمسك العينَ قبل العنوان. */}
        <img
          src="/intel.webp"
          alt=""
          aria-hidden="true"
          width={815}
          height={310}
          className="order-first h-auto w-full select-none lg:order-none"
        />

        <div className="text-start">
          <h2 className="font-display text-[clamp(1.5rem,2.4vw,2rem)] leading-tight font-bold text-brand-deep">
            {t("ذكاء السوق العقاري")}
          </h2>
          <p className="mt-2 text-body font-semibold text-ink">
            {t("بيانات دقيقة .. تحليلات عميقة .. قرارات أذكى")}
          </p>

          <ul className="mt-6 grid gap-4 sm:grid-cols-3">
            {CLAIMS.map((c) => (
              <li key={c.t} className="flex flex-col gap-1.5">
                <span className="text-brand" aria-hidden="true">{c.icon}</span>
                <span className="font-semibold text-title">{t(c.t)}</span>
                <span className="text-micro leading-snug text-muted">{t(c.b)}</span>
              </li>
            ))}
          </ul>

          <a
            href={href("/intelligence")}
            className="mt-7 inline-flex items-center gap-2 rounded-full bg-brand-deep px-7 py-3.5 font-semibold text-on-dark no-underline transition-colors duration-150 hover:bg-brand hover:no-underline"
          >
            {t("اكتشف مؤشرات السوق")}
            <ChevronIcon size={16} />
          </a>
          {/* الوسمُ ملتصقٌ بالزرّ لا في حاشيةٍ أسفل الصفحة: من يقرأ الزرَّ
              يقرأه. */}
          <p className="mt-2.5 text-micro text-faint">
            {t("المنتج قيد البناء — الصفحة تشرحه وتعرض شكل مؤشراته.")}
          </p>
        </div>
      </div>
    </section>
  );
}
