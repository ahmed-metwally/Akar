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
  tone?: "light" | "paper" | "dark" | "gold";
  children: ReactNode;
  className?: string;
}) {
  const GROUND = {
    light: "bg-mist text-ink",
    paper: "bg-paper text-ink",
    dark: "bg-navy text-on-dark",
    gold: "bg-gold text-navy-deep",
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
export function SectionHeading({
  lead,
  accent,
  tone = "light",
}: {
  lead: string;
  accent?: string;
  tone?: "light" | "dark";
}) {
  const ink = tone === "dark" ? "text-on-dark" : "text-title";
  const rule = tone === "dark" ? "bg-on-dark/25" : "bg-edge";

  return (
    <header className="mb-10 text-center">
      <h2 className={`font-display text-display ${ink}`}>
        {lead} {accent ? <span className="text-gold">{accent}</span> : null}
      </h2>
      <div className="mt-4 flex items-center justify-center gap-3" aria-hidden="true">
        <span className={`h-px w-20 ${rule}`} />
        <span className="size-2 rotate-45 bg-gold" />
        <span className={`h-px w-20 ${rule}`} />
      </div>
    </header>
  );
}
