"use client";

import { useEffect, useRef, useState } from "react";
import {
  AreaIcon, BoltIcon, ChatIcon, ChevronIcon, ClockIcon, GridIcon, InfoIcon,
  ScaleIcon, SearchIcon, ShieldIcon, TagIcon,
} from "./icons";
import { STEPS } from "./steps";
import { useReveal } from "./useReveal";

/**
 * كيف تعمل المنصة: ثماني خطواتٍ من التسجيل إلى التواصل.
 *
 * ═══ وترتيبُ الدفع من القرار لا من النموذج ═══
 *
 * نموذجُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦) يضع «سداد الرسوم» خطوةً خامسةً **قبل**
 * مراجعة الإعلان. وMELK-0010 يقول عكسَه صراحةً: «المراجعة مجاناً، والألف جنيه
 * تُحصَّل عند لحظة النشر بعد قبول المراجِع» — وبطاقةُ «مالك عقار» فوق هذه
 * الصفحة نفسِها تقول «التحصيلُ بعد القبول لا قبله».
 *
 * **وصفحةٌ تقول القولين معاً عن المال أسوأُ من صفحةٍ لا تقول شيئاً.** فسُئل
 * مالكُ المنتج، واختار إبقاءَ القرار. فالسدادُ هنا سادسٌ بعد المراجعة.
 *
 * ═══ والقسمُ يمشي أمام العين ═══
 *
 * **ثماني بطاقاتٍ ساكنةٍ لا تُقرأ**: العينُ تراها جدولاً فتقفز إلى ما بعده.
 * فالقسمُ يمشي خطوةً خطوة — تُضاء الواحدةُ ويُضاء السهمُ الداخلُ إليها، فيتتبّع
 * الزائرُ المسارَ بلا أن يقرأ الأرقام.
 *
 * **ويبدأ حين يُرى لا حين تُحمّل الصفحة**: كانت حركةُ الدخول `animate-rise`
 * تنتهي كلُّها والقسمُ ما زال تحت الطيّ بألفِ بكسل، فيصل إليه الزائرُ وقد فاتته.
 * و`IntersectionObserver` يؤخّرها إلى لحظة الظهور — وهو **المكسبُ الحقيقيُّ**
 * من تحويل المكوّن إلى مكوّن عميل، لا الدورةُ نفسُها.
 *
 * **والمرورُ يُثبّت ويُوقف**: من أراد أن يقرأ بطاقةً بعينها أوقف المشيَ بمجرّد
 * أن يضع المؤشّر عليها — وإلا طاردته الإضاءةُ وهو يقرأ.
 *
 * **ومن طلب تقليلَ الحركة لا يمشي عنده شيء**: لا دورةَ ولا دخول، والبطاقاتُ
 * كلُّها ظاهرةٌ من أوّل لحظة. والحركةُ زينةٌ، والمعنى في النصِّ والترقيم.
 *
 * ═══ والمرحلةُ الرابعةُ موسومةٌ بأنها لم تُبنَ ═══
 *
 * «ذكاءُ السوق» (MELK-0041) طبقةُ تحليلٍ فوق المراحل الثلاث، وقرارُها مكتوبٌ
 * ولا سطرَ منها قائمٌ بعد. وعرضُها بلا وسمٍ يَعِد الزائرَ بما لا يجده — وهو
 * أغلى ما تخسره منصةٌ رأسُ مالها الثقة. فالوسمُ جزءٌ من الصدق لا من الزينة.
 */

const AFTER = [
  { icon: <SearchIcon size={20} />, t: "الباحثُ يكتشف العقار" },
  { icon: <ChatIcon size={20} />, t: "يُرسل استفسارَه عبر مِلْك" },
  { icon: <ShieldIcon size={20} />, t: "يتواصل المالكُ دون كشفِ رقم هاتفه" },
] as const;

/** مؤشّراتُ المرحلة الرابعة — MELK-0041. ولا رقمَ في أيٍّ منها: لا بياناتِ بعد. */
const INTEL = [
  { icon: <TagIcon size={22} />, t: "مؤشّرُ الأسعار", b: "متوسّطُ سعرِ المتر بكلِّ منطقة." },
  { icon: <BoltIcon size={22} />, t: "التنبّؤُ بالأسعار", b: "اتجاهاتُ الأسعار المتوقَّعة." },
  { icon: <AreaIcon size={22} />, t: "التحليلُ الجغرافي", b: "مقارنةُ الأحياء والمحافظات." },
  { icon: <GridIcon size={22} />, t: "مؤشّراتُ السوق", b: "العرضُ والطلبُ وحركةُ الإعلانات." },
  { icon: <ScaleIcon size={22} />, t: "تقييمُ العقار", b: "تقديرُ نطاقِ السعر العادل." },
  { icon: <ClockIcon size={22} />, t: "مؤشّرُ السيولة", b: "مدّةُ بقاء الإعلانات وسرعةُ البيع." },
] as const;

/** زمنُ بقاء الخطوة مضاءةً. 1.7 ثانية: أقلُّ منها يُربك، وأكثرُ يُمِلّ. */
const DWELL = 1700;

export function HowItWorks() {
  const { ref, shown, armed } = useReveal<HTMLOListElement>();
  const [active, setActive] = useState(0);
  const [held, setHeld] = useState(0);
  const reduced = useRef(false);

  useEffect(() => {
    reduced.current =
      typeof matchMedia === "function" &&
      matchMedia("(prefers-reduced-motion: reduce)").matches;
  }, []);

  useEffect(() => {
    // لا تمشي قبل أن تُرى، ولا وهي تحت المؤشّر، ولا عند من طلب تقليلَ الحركة.
    if (!shown || held || reduced.current) return;
    const id = setInterval(() => setActive((n) => (n % STEPS.length) + 1), DWELL);
    return () => clearInterval(id);
  }, [shown, held]);

  const lit = held || active;

  return (
    <>
      {/* ═══ الخطواتُ الثماني ═══
          أربعةٌ في الصفّ على الواسعة كما في النموذج، واثنتان ثم واحدةٌ كلّما
          ضاقت. والسهمُ بين البطاقتين يظهر على أربعةِ أعمدةٍ وحدَها: على عمودين
          يشير إلى الجهة الخطأ في نهاية الصفّ، وعلى عمودٍ واحدٍ لا معنى له. */}
      <ol ref={ref} className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        {STEPS.map((s, i) => {
          const on = lit === s.n;
          return (
            <li
              key={s.n}
              className="relative transition-[opacity,transform] duration-500 ease-out"
              style={{
                transitionDelay: `${i * 70}ms`,
                // **ظاهرٌ ما لم يُسلَّح**: انظر `useReveal` — الخادمُ لا يُسلِّح.
                opacity: armed && !shown ? 0 : 1,
                transform: armed && !shown ? "translateY(14px)" : "none",
              }}
              onMouseEnter={() => setHeld(s.n)}
              onMouseLeave={() => setHeld(0)}
            >
              {/* السهمُ الداخلُ إلى الخطوة يُضاء معها: الحركةُ تُقرأ مساراً لا
                  وميضَ بطاقاتٍ متفرّقة. */}
              {i % 4 !== 0 ? (
                <span
                  className={[
                    "absolute -start-[1.85rem] top-1/2 z-10 hidden size-7 -translate-y-1/2 place-items-center rounded-full text-on-dark xl:grid",
                    "transition-[background-color,transform] duration-300",
                    on ? "scale-125 bg-brand" : "bg-brand-deep",
                  ].join(" ")}
                  aria-hidden="true"
                >
                  <ChevronIcon size={13} />
                </span>
              ) : null}

              <div
                className={[
                  "flex h-full flex-col items-center gap-2 rounded-[18px] border bg-paper px-5 pt-7 pb-6 text-center",
                  "transition-[transform,border-color,box-shadow] duration-300 ease-out",
                  on
                    ? "-translate-y-1.5 border-brand shadow-[0_26px_56px_-28px_rgb(113_75_103/0.75)]"
                    : "border-hair/70 shadow-[0_16px_40px_-30px_rgb(17_24_39/0.45)]",
                ].join(" ")}
              >
                {/* الرقمُ في جهة البداية فوق الحافّة — من النموذج. */}
                <span
                  className={[
                    "absolute -top-2 start-3 grid size-9 place-items-center rounded-full text-small font-bold text-on-dark tabular-nums",
                    "transition-[background-color,transform] duration-300",
                    on ? "scale-110 bg-brand" : "bg-brand-deep",
                  ].join(" ")}
                >
                  {s.n.toLocaleString("ar-EG")}
                </span>
                <span
                  className={[
                    "grid size-14 place-items-center rounded-[14px] transition-colors duration-300",
                    on ? "bg-brand text-on-dark" : "bg-brand-wash text-brand",
                  ].join(" ")}
                  aria-hidden="true"
                >
                  {s.icon}
                </span>
                <h3 className="mt-1 font-display text-[1.0625rem] font-bold text-brand-deep">{s.t}</h3>
                <p className="text-small leading-relaxed text-muted">{s.b}</p>
              </div>
            </li>
          );
        })}
      </ol>

      {/* ═══ شريطُ ما بعد النشر ═══ */}
      <div className="relative mt-12 rounded-[18px] border border-brand-soft/35 bg-brand-wash/70 px-5 pt-8 pb-5">
        <span className="absolute -top-4 start-1/2 -translate-x-1/2 rounded-full bg-brand-deep px-6 py-2 text-small font-bold text-on-dark">
          بعد النشر
        </span>
        <ol className="flex flex-wrap items-center justify-center gap-x-4 gap-y-3">
          {AFTER.map((a, i) => (
            <li key={a.t} className="flex items-center gap-4">
              {i > 0 ? (
                <span className="text-brand" aria-hidden="true">
                  <ChevronIcon size={16} />
                </span>
              ) : null}
              <span className="flex items-center gap-2.5 text-small font-semibold text-brand-deep">
                <span className="text-brand" aria-hidden="true">{a.icon}</span>
                {a.t}
              </span>
            </li>
          ))}
        </ol>
      </div>

      {/* ═══ حاشيتان لا زينةَ فيهما ═══
          الأولى قاعدةٌ تشغيلية، والثانيةُ **تحديدُ مسؤولية**: المراجعةُ فحصُ
          اتّساقٍ لا حكمٌ قانوني، وإيهامُ العكس أخطرُ ما تقوله منصةٌ تراجع ورقاً. */}
      <ul className="mt-5 flex flex-wrap items-start justify-center gap-x-6 gap-y-3 text-micro text-muted">
        <li className="flex max-w-[46ch] items-start gap-2">
          <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={15} /></span>
          أيُّ تعديلٍ جوهريٍّ في السعر يحتاج موافقةً جديدةً من المالك، وتُحفظ تغيّراتُ السعر في سجلِّ العقار.
        </li>
        <li className="flex max-w-[42ch] items-start gap-2">
          <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><ShieldIcon size={15} /></span>
          مراجعةُ المستندات لا تُعدّ ضماناً قانونياً مطلقاً.
        </li>
      </ul>

      {/* ═══ المرحلةُ الرابعة ═══ */}
      <div className="mt-12 rounded-[22px] border border-hair/70 bg-paper p-6 lg:p-8">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="flex items-center gap-3 text-micro font-bold tracking-[0.18em] text-brand-deep">
              <span
                className="h-[3px] w-10 rounded-full"
                style={{ background: "linear-gradient(to left, currentColor, transparent)" }}
                aria-hidden="true"
              />
              المرحلةُ الرابعة
            </p>
            <h3 className="mt-2 font-display text-title font-bold text-title">
              ذكاءُ السوق العقاري
            </h3>
            <p className="mt-1 text-body text-muted">السوقُ بالأرقام فوق المراحل الثلاث.</p>
          </div>
          {/* وسمٌ صادقٌ لا زينة — انظر رأسَ الملف. */}
          <span className="rounded-full bg-panel px-3.5 py-1.5 text-micro font-semibold text-muted">
            لم تُبنَ بعد
          </span>
        </div>

        <ul className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {INTEL.map((m) => (
            <li key={m.t} className="flex items-start gap-3 rounded-[14px] bg-mist px-4 py-3.5">
              <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true">{m.icon}</span>
              <span>
                <span className="block font-semibold text-title">{m.t}</span>
                <span className="block text-small text-muted">{m.b}</span>
              </span>
            </li>
          ))}
        </ul>

        {/* **الفرقُ بين أربعة أنواعٍ من البيانات** هو ما يجعل المؤشّرَ موثوقاً أو
            كذباً مهذّباً — وMELK-0007 يمنع أصلاً أن يُقرأ سعرُ إعلانٍ على أنه
            سعرُ بيع. فالسطرُ هنا تنبيهٌ مبكّرٌ لا حاشية. */}
        <p className="mt-5 flex items-start gap-2 text-micro text-muted">
          <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={15} /></span>
          لا يُعرض متوسّطُ أسعار الإعلانات على أنه متوسّطُ أسعار البيع الفعلي — والفرقُ بينهما مكتوبٌ في قرارِ المنصة.
        </p>
      </div>
    </>
  );
}
