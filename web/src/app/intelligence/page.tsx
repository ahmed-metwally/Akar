import type { Metadata } from "next";
import { Band, SectionHeading } from "@/components/Band";
import { MarketIntel } from "@/components/MarketIntel";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { UtilityBar } from "@/components/UtilityBar";
import { ChevronIcon, InfoIcon } from "@/components/icons";

export const metadata: Metadata = {
  title: "MELK Intelligence — ذكاءُ السوق العقاري",
  description:
    "مؤشّراتُ سعر المتر والتنبّؤ والتحليل الجغرافي وتقييم العقار ومؤشّر السيولة — منتجُ التحليل داخل مِلْك، قيدَ البناء.",
};

/**
 * صفحةُ منتج **MELK Intelligence** (MELK-0041).
 *
 * ═══ ولمَ صفحةٌ لمنتجٍ لم يُبنَ ═══
 *
 * لأنّ البابَ على الرئيسية يَعِد، والوعدُ يحتاج ما خلفه. والصفحةُ تفعل ثلاثة
 * أشياءَ لا يفعلها شريطٌ ترويجي: تشرح ما يجيبه المؤشّر بأسئلةٍ بعينها، وتُري
 * شكلَه موسوماً بأنه شكل، **وتقول صراحةً إنه لم يُبنَ بعد** وتفتح باباً لمن
 * يريد أن يُخبَر.
 *
 * ولا رقمَ تعهّديٌّ فيها: لا عتبةَ دقّةٍ ولا موعدَ إطلاق. المنهجيةُ تُشرح،
 * والقيمُ تُحدَّد حين تُبنى.
 *
 * ═══ والتفريقُ بين أنواع البيانات في صلب الصفحة لا في حاشيتها ═══
 *
 * هو الفرقُ بين مؤشّرٍ موثوقٍ وكذبٍ مهذّب، وهو MELK-0007 ممتدّاً إلى طبقة
 * التحليل. ومنصّةٌ تعرض متوسّطَ أسعار الإعلانات على أنه متوسّطُ أسعار البيع
 * تخسر ثقتَها مرّةً واحدةً إلى الأبد.
 */
const ANSWERS = [
  "هل المنطقةُ في اتجاه صعودٍ أم هبوط؟",
  "ما متوسّطُ سعر المتر للشقق المشابهة؟",
  "ما الفرقُ بين أسعار الأحياء المجاورة؟",
  "هل السعرُ المطلوب أعلى من نطاق السوق؟",
  "ما توقّعاتُ الأسعار للفترة القادمة؟",
] as const;

const KINDS = [
  { t: "أسعارُ الإعلانات", b: "السعرُ الذي يطلبه المالك." },
  { t: "أسعارُ الصفقات الفعلية", b: "السعرُ الذي تمّ البيعُ به، عند توفُّر بياناتٍ موثوقة." },
  { t: "القيمةُ التقديرية", b: "نطاقُ سعرٍ متوقَّعٍ للعقار." },
  { t: "التنبّؤُ المستقبلي", b: "اتجاهٌ محتملٌ للأسعار مع مستوى ثقة." },
] as const;

export default function IntelligencePage() {
  return (
    <>
      <UtilityBar />
      <TopBar current="/intelligence" />

      <main>
        <Band tone="mist">
          <div className="grid items-center gap-8 lg:grid-cols-[1.1fr_1fr]">
            <div>
              <p className="mb-3 flex items-center gap-3 text-micro font-bold tracking-[0.18em] text-brand-deep">
                <span
                  className="h-[3px] w-10 rounded-full"
                  style={{ background: "linear-gradient(to left, currentColor, transparent)" }}
                  aria-hidden="true"
                />
                MELK Intelligence
              </p>
              <h1 className="font-display text-display leading-tight font-bold text-title">
                ذكاءُ السوق <span className="text-brand-deep">العقاري</span>
              </h1>
              <p className="mt-3 max-w-[58ch] text-body text-muted">
                طبقةُ تحليلٍ تعمل فوق كلِّ ما يمرّ بالمنصة: سعرٌ له تاريخ، ومنطقةٌ
                لها حدودٌ رسمية، ووحدةٌ تُقارَن بمثيلاتها. ليست قسماً في موقع
                إعلانات — هي ما يفرّق مِلْك عنها.
              </p>
              <p className="mt-5 inline-flex items-center gap-2 rounded-full bg-panel px-4 py-2 text-small font-semibold text-muted">
                قيدَ البناء — لا بياناتٍ بعد
              </p>
            </div>
            <img
              src="/intel.webp"
              alt=""
              aria-hidden="true"
              width={815}
              height={310}
              className="h-auto w-full select-none"
            />
          </div>
        </Band>

        <Band tone="paper">
          <SectionHeading
            eyebrow="ما الذي يجيبه"
            lead="أسئلةٌ لا يجيبها"
            accent="موقعُ إعلانات"
            note="الإعلانُ يقول «هذه شقّةٌ بهذا السعر». والمؤشّرُ يقول إن كان السعرُ عادلاً."
          />
          <ul className="grid gap-3 sm:grid-cols-2">
            {ANSWERS.map((q) => (
              <li
                key={q}
                className="flex items-start gap-3 rounded-[14px] border border-hair/70 bg-mist px-4 py-3.5 text-body text-ink"
              >
                <span className="mt-1 shrink-0 text-brand" aria-hidden="true">
                  <ChevronIcon size={15} />
                </span>
                {q}
              </li>
            ))}
          </ul>
        </Band>

        <Band tone="mist">
          <SectionHeading
            eyebrow="شكلُ المؤشّرات"
            lead="هكذا ستبدو"
            accent="اللوحة"
            note="الأرقامُ كلُّها افتراضيةٌ لتوضيح الشكل — لا بياناتٍ بعد."
          />
          <MarketIntel />
        </Band>

        <Band tone="paper">
          <SectionHeading
            eyebrow="شرطُ الثقة"
            lead="أربعةُ أنواعٍ من"
            accent="البيانات"
            note="لا يُخلط بينها، ولا يُعرض متوسّطُ أسعار الإعلانات على أنه متوسّطُ أسعار البيع الفعلي."
          />
          <ul className="grid gap-4 sm:grid-cols-2">
            {KINDS.map((k) => (
              <li key={k.t} className="rounded-[14px] border border-hair/70 bg-mist p-5">
                <p className="font-display font-bold text-brand-deep">{k.t}</p>
                <p className="mt-1 text-small text-muted">{k.b}</p>
              </li>
            ))}
          </ul>
          <p className="mt-5 flex items-start gap-2 text-micro text-muted">
            <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={15} /></span>
            ولهذا تُحفظ وقائعُ السعر بتواريخها على العقار نفسِه منذ اليوم الأول:
            تحليلٌ يبدأ بعد تجمُّع الإعلانات يبدأ بلا ماضٍ، والماضي هو كلُّ ما يُحلَّل.
          </p>
        </Band>

        <Band tone="paper" className="border-t border-hair">
          <div className="flex flex-wrap items-center justify-between gap-5">
            <div>
              <h2 className="font-display text-title font-bold text-title">تريد أن تُخبَر حين تُفتح؟</h2>
              <p className="mt-1 text-body text-muted">
                اكتب لنا، ونعود إليك حين تصير اللوحةُ حقيقيةً — بلا رسائلَ قبل ذلك.
              </p>
            </div>
            <a
              href="/contact"
              className="inline-flex items-center gap-2 rounded-full bg-brand-deep px-7 py-3.5 font-semibold text-on-dark no-underline transition-colors duration-150 hover:bg-brand hover:no-underline"
            >
              تواصل معنا
              <ChevronIcon size={16} />
            </a>
          </div>
        </Band>
      </main>

      <SiteFooter />
    </>
  );
}
