import type { AnchorHTMLAttributes, ButtonHTMLAttributes, ReactNode } from "react";

/** الزرُّ: بنفسجيٌّ ممتلئ، أو داكنٌ، أو محدَّدٌ على أبيض.
 *
 *  **مكوّنٌ لا صنفٌ في CSS.** الزرُّ يظهر في ثمانيةٍ وثلاثين موضعاً بأربع
 *  صور، وصنفُ `btn btn--sm` يُكتب بيدٍ في كلٍّ منها — فيُنسى `btn` مرةً
 *  ويُكتب `btn--small` مرةً، ولا شيءَ يقول. وهنا الصورُ نوعٌ يفحصه المترجم.
 *
 *  ويُصيَّر `<a>` إذا أُعطي `href` و`<button>` إن لم يُعطَ: زرٌّ ينتقل بك يجب
 *  أن يكون رابطاً — تفتحه في لسانٍ جديد، وقارئُ الشاشة يُعلنه رابطاً.
 */

type Tone = "accent" | "shell" | "outline";
type Size = "sm" | "md" | "lg";

const TONE: Record<Tone, string> = {
  // **أبيضُ على البنفسجيّ** كما في أودو: الزرُّ الأساسيُّ عنده
  // `--o-cc2-btn-primary-text: #FFFFFF`. وكان النصُّ داكناً على الذهبيِّ
  // القديم، ونقلُه كما هو على بنفسجيٍّ غامقٍ يُسقط التباينَ إلى 2.4:1.
  accent:
    "border-transparent bg-brand text-on-dark font-semibold " +
    "hover:bg-brand-lift hover:text-on-dark",
  shell:
    "border-transparent bg-shell text-on-dark font-semibold " +
    "hover:bg-shell-soft hover:text-on-dark",
  outline:
    "border-edge bg-transparent font-semibold text-title " +
    "hover:border-brand hover:bg-brand-wash hover:text-brand",
};

const SIZE: Record<Size, string> = {
  sm: "min-h-[38px] px-4 py-2 text-[13.5px]",
  md: "min-h-[42px] px-[22px] py-2.5 text-[14.5px]",
  lg: "min-h-[52px] px-[34px] py-3.5 text-base",
};

/** أصنافُ الزرّ بلا مكوّن — لمواضعَ قائمةٍ يبقى فيها الوسمُ كما هو.
 *
 *  **ولماذا دالةٌ لا سلسلةٌ تُكتب بيد**: الصورةُ الواحدة ثمانيةُ أصناف، وكتابتُها
 *  في عشرين موضعاً تعني عشرين نسخةً تتباعد مع أولِ تعديل. وهنا موضعٌ واحد.
 */
export function btnClass(tone: Tone = "accent", size: Size = "md", extra?: string) {
  return classes(tone, size, extra);
}

function classes(tone: Tone, size: Size, extra?: string) {
  return [
    "inline-flex cursor-pointer items-center justify-center gap-2",
    "rounded-card border font-semibold hover:no-underline",
    TONE[tone],
    SIZE[size],
    extra,
  ]
    .filter(Boolean)
    .join(" ");
}

type Common = { tone?: Tone; size?: Size; children: ReactNode; className?: string };

export function Btn({
  tone = "accent",
  size = "md",
  className,
  children,
  ...rest
}: Common & ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button className={classes(tone, size, className)} {...rest}>
      {children}
    </button>
  );
}

export function BtnLink({
  tone = "accent",
  size = "md",
  className,
  children,
  ...rest
}: Common & AnchorHTMLAttributes<HTMLAnchorElement>) {
  return (
    <a className={classes(tone, size, className)} {...rest}>
      {children}
    </a>
  );
}
