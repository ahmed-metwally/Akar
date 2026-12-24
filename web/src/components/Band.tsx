import type { ReactNode } from "react";

/** شريطٌ بعرض الشاشة — والصفحةُ تُبنى منها متناوبةً فاتحاً وداكناً.
 *
 *  **هذا هو إيقاعُ المرجع**: لا صفحةٌ بيضاءُ طويلةٌ فيها بطاقاتٌ متفرّقة، بل
 *  أشرطةٌ كاملةُ العرض يتبادل لونُها. والتناوبُ يفصل الأقسامَ بغير عناوينَ
 *  ثقيلةٍ ولا خطوطٍ فاصلة: العينُ تعرف أنها انتقلت لأن الأرضيةَ تغيّرت.
 */
export function Band({
  tone = "light",
  children,
  className = "",
}: {
  tone?: "light" | "mist" | "paper" | "dark" | "brand";
  children: ReactNode;
  className?: string;
}) {
  const GROUND = {
    light: "bg-mist text-ink",
    mist: "bg-mist text-ink",
    paper: "bg-paper text-ink",
    dark: "bg-shell text-on-dark",
    brand: "bg-brand text-shell",
  } as const;

  return (
    <section className={`w-full ${GROUND[tone]} ${className}`}>
      <div className="mx-auto max-w-[1180px] px-6 py-14 lg:py-16">{children}</div>
    </section>
  );
}

/** عنوانُ قسمٍ في الوسط، تحته خيطٌ ومعيَّن.
 *
 *  **الجزءُ الأخيرُ من العنوان بالذهبي** — هذه علامةُ المرجع المميّزة، وهي
 *  تُغني عن عنوانٍ فرعيٍّ ثانٍ: الكلمةُ الملوّنةُ تحمل الموضوعَ والباقي سياق.
 *
 *  والمعيَّنُ في منتصف الخيط لا في طرفه: في RTL الطرفان ينقلبان، والمنتصفُ
 *  لا ينقلب — فالزينةُ الوسطى وحدَها تنجو من تبديل الاتجاه بلا قاعدةٍ ثانية.
 */
/** عنوانُ قسمٍ على نسَق المرجع: خيطٌ ذهبيٌّ قصير، فسطرٌ صغيرٌ مُباعَدُ الحروف،
 *  فالعنوانُ الكبيرُ بالخطِّ المُشَرَّف، فسطرٌ رماديٌّ يشرح.
 *
 *  **ومحاذٍ للبداية لا موسَّط.** كان موسَّطاً تحته مُعيَّن، وذلك يُجبر العينَ
 *  أن تعود إلى منتصف السطر بعد كلِّ عنوان، ولا يُعطي القسمَ سطراً يشرحه.
 *  والمحاذي يُحاذي أولَ بطاقةٍ تحته، فيُقرأ العنوانُ والشبكةُ عموداً واحداً.
 *
 *  والسطرُ الصغيرُ فوقه يحمل **ما لا يسعه العنوان**: نوعَ القسم أو شرطَه، لا
 *  ترجمةً لعنوانه. وبغيره يسقط الخيطُ معه.
 */
export function SectionHeading({
  lead,
  accent,
  eyebrow,
  note,
  tone = "light",
}: {
  lead: string;
  accent?: string;
  /** السطرُ الصغيرُ فوق العنوان. بغيره لا يُرسم الخيط. */
  eyebrow?: string;
  /** سطرٌ يشرح القسم تحت العنوان. */
  note?: string;
  tone?: "light" | "dark";
}) {
  const ink = tone === "dark" ? "text-on-dark" : "text-title";
  const sub = tone === "dark" ? "text-on-dark/75" : "text-muted";
  const mark = tone === "dark" ? "text-brand-lift" : "text-brand-deep";

  return (
    <header className="mb-9 max-w-[62ch]">
      {eyebrow ? (
        <p className={`mb-3 flex items-center gap-3 text-micro font-bold tracking-[0.18em] ${mark}`}>
          {/* خيطٌ متدرّجٌ لا مصمت: يبدأ من لون النصّ عند الكلمة ويتلاشى بعيداً
              عنها — كما في نموذج مالك المنتج. والاتجاهُ `to left` فيزيائيٌّ
              بحكم أنّ الصفحةَ كلَّها RTL والحاجبُ يسار الكلمة دائماً. */}
          <span
            className="h-[3px] w-10 rounded-full"
            style={{ background: "linear-gradient(to left, currentColor, transparent)" }}
            aria-hidden="true"
          />
          {eyebrow}
        </p>
      ) : null}

      <h2 className={`font-display text-display leading-tight text-balance ${ink}`}>
        {lead} {accent ? <span className="text-brand-deep">{accent}</span> : null}
      </h2>

      {note ? <p className={`mt-3 text-body ${sub}`}>{note}</p> : null}
    </header>
  );
}
