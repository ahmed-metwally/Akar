"use client";

import { useEffect, useRef, useState } from "react";
import { InfoIcon, SealIcon } from "./icons";
import { STEPS } from "./steps";
import { useReveal } from "./useReveal";
import { useT } from "@/lib/i18n/client";

/**
 * لوحةُ متابعة حالة العقار — خطُّ زمنٍ يسري، لا قائمةُ حالاتٍ ساكنة.
 *
 * ═══ ولمَ خطُّ زمنٍ لا قائمة ═══
 *
 * قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦): اللوحةُ تُبيّن **تسلسلَ الحالة**. وقائمةٌ
 * بعلاماتِ إنجازٍ تقول «أين وصل»، ولا تقول **أنّ هناك سيراً أصلاً**. فالقضبانُ
 * الرأسيُّ يمتلئ من خطوةٍ إلى التي تليها، فيُقرأ التقدُّمُ حركةً لا جدولاً.
 *
 * **والخطوةُ الجاريةُ تُعلَّم بحلقةٍ نابضة** لا بلونٍ وحدَه، ومعها كلمةٌ
 * مكتوبة: «تمّ · جارٍ الآن · لم يبدأ». واللونُ وحدَه لا يحمل معنىً لمن لا
 * يميّزه ولا لقارئ الشاشة.
 *
 * **وبطاقةُ الحدث تتبع الخطوةَ الجارية**: نصُّها من `STEPS` نفسِها، فلا سطرَ
 * مكتوبٌ مرّتين ولا يفترق الاثنان عند أوّل تعديل.
 *
 * ═══ وبطاقةُ الحدث تطفو في جهة النهاية ═══
 *
 * كما في المرجع الإنجليزيِّ تماماً (أعلى اليسار)، فوق القائمة لا بجانبها.
 * وتسقط الطفوُ دون `md`: بطاقتان متراكبتان في عرض الهاتف تُخفي إحداهما الأخرى.
 *
 * ═══ وما يُسلَّم من الخادم حالةٌ تامّة ═══
 *
 * الحالةُ الابتدائيةُ خطوةٌ بعينها (الخامسة) لا صفر: فيُسلَّم من الخادم خطُّ
 * زمنٍ مقروءٌ كاملاً لمن لا جافاسكربتَ عنده، ويطابق ما يبنيه العميلُ عند
 * الترطيب. ثم يأخذ السيرُ مكانَه بعد الظهور.
 *
 * ═══ وموسومةٌ «نموذجٌ توضيحي» ═══
 *
 * الحالاتُ حقيقيةٌ في النظام — هي خطواتُ `HowItWorks` نفسُها — **واللوحةُ التي
 * يراها المالكُ لحسابه لم تُفتح بعد**: التسجيلُ نفسُه «قيدَ الإعداد» في
 * `/account`. فعرضُها بلا وسمٍ يجعل الزائرَ يبحث عن شاشةٍ لا يجدها ويظنُّ أنه
 * أخطأ هو.
 */

/** الخطوةُ الجاريةُ في التصيير الأول — وهي أيضاً ما يبدأ منه السير. */
const START = 5;
/** زمنُ الخطوة. أبطأُ من دورة «كيف تعمل»: هنا يُقرأ سطرٌ كاملٌ في البطاقة. */
const DWELL = 2100;

export function StatusTracker() {
  const { t } = useT();
  const { ref, shown } = useReveal<HTMLDivElement>();
  const [cur, setCur] = useState(START);
  const [held, setHeld] = useState(false);
  const reduced = useRef(false);

  useEffect(() => {
    reduced.current =
      typeof matchMedia === "function" &&
      matchMedia("(prefers-reduced-motion: reduce)").matches;
  }, []);

  useEffect(() => {
    if (!shown || held || reduced.current) return;
    const id = setInterval(
      () => setCur((n) => (n >= STEPS.length ? 1 : n + 1)),
      DWELL,
    );
    return () => clearInterval(id);
  }, [shown, held]);

  const step = STEPS[cur - 1]!;
  const next = STEPS[cur] ?? null;
  const fill = ((cur - 1) / (STEPS.length - 1)) * 100;

  return (
    <div ref={ref} className="relative" onMouseEnter={() => setHeld(true)} onMouseLeave={() => setHeld(false)}>
      <span
        className="pointer-events-none absolute inset-x-6 bottom-4 top-16 -z-10 rounded-[28px] bg-brand-wash/70"
        aria-hidden="true"
      />

      {/* ═══ بطاقةُ الحدث الجاري ═══ */}
      <div className="relative z-10 rounded-[16px] border border-hair/70 bg-paper p-4 shadow-[0_18px_40px_-24px_rgb(17_24_39/0.5)] md:absolute md:-top-6 md:end-0 md:w-[62%]">
        <p className="flex items-center gap-2.5 font-display font-bold text-brand-deep">
          <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-brand-wash text-brand" aria-hidden="true">
            <SealIcon size={18} />
          </span>
          {t(step.t)}
        </p>
        <p className="mt-2 ps-[3.125rem] text-small text-ink">{t(step.b)}</p>

        <span className="my-2 ms-[1.125rem] block h-6 w-px bg-brand-soft/60" aria-hidden="true" />

        <p className="flex items-center gap-2.5 font-display font-bold text-faint">
          <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-panel text-faint" aria-hidden="true">
            <SealIcon size={18} />
          </span>
          {next ? t(next.t) : t("اكتمل المسار")}
        </p>
      </div>

      {/* ═══ خطُّ الزمن ═══ */}
      <div className="relative mt-5 rounded-[18px] border border-hair/70 bg-paper p-5 shadow-[0_22px_52px_-32px_rgb(17_24_39/0.45)] md:mt-0 md:me-auto md:w-[72%] md:pt-24">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-[1.0625rem] font-bold text-title">{t("تابع حالة عقارك")}</h3>
          <span className="rounded-full bg-panel px-3 py-1 text-micro font-semibold text-muted">{t("نموذج توضيحي")}</span>
        </div>

        <ol className="relative">
          {/* القضيبُ: أثرٌ باهتٌ، وفوقه ما سُلك منه. و`top/bottom` بنصف ارتفاع
              الصفّ كي يبدأ من مركز أوّل عقدةٍ وينتهي عند مركز آخرها. */}
          <span
            className="pointer-events-none absolute start-[0.5625rem] top-5 bottom-5 w-[2px] rounded-full bg-hair"
            aria-hidden="true"
          />
          <span
            className="pointer-events-none absolute start-[0.5625rem] top-5 w-[2px] rounded-full bg-brand"
            style={{
              height: `calc((100% - 2.5rem) * ${fill / 100})`,
              transition: "height .55s cubic-bezier(.22,.9,.3,1)",
            }}
            aria-hidden="true"
          />

          {STEPS.map((s) => {
            const done = s.n < cur;
            const now = s.n === cur;
            return (
              <li
                key={s.n}
                className={[
                  "relative flex items-center gap-3 rounded-[10px] py-2 pe-3 ps-8 text-small",
                  "transition-colors duration-300",
                  now ? "bg-brand-wash font-bold text-brand-deep" : done ? "text-ink" : "text-faint",
                ].join(" ")}
              >
                {/* العقدةُ على القضيب */}
                {/* العقدةُ مركزُها على مركز القضيب: القضيبُ يبدأ عند 9px
                    وعرضُه 2، فمركزُه 10؛ والعقدةُ 18، فبدايتُها 1. */}
                <span
                  className="absolute start-px grid size-[18px] place-items-center rounded-full"
                  aria-hidden="true"
                >
                  {done ? (
                    <span className="grid size-[18px] place-items-center rounded-full bg-brand text-on-dark">
                      <CheckIcon />
                    </span>
                  ) : now ? (
                    <span className="relative grid size-[18px] place-items-center">
                      {/* نبضةٌ تقول «يحدث الآن» — وتسقط عند من طلب تقليل الحركة. */}
                      <span className="absolute inset-0 rounded-full bg-brand/35 motion-safe:animate-ping" />
                      <span className="relative size-[11px] rounded-full bg-brand ring-2 ring-paper" />
                    </span>
                  ) : (
                    <span className="size-[11px] rounded-full border-2 border-edge bg-paper" />
                  )}
                </span>

                {t(s.t)}

                <span className="ms-auto shrink-0 text-micro font-semibold">
                  {done ? t("تم") : now ? t("جار الآن") : t("لم يبدأ")}
                </span>
              </li>
            );
          })}
        </ol>

        <p className="mt-4 flex items-start gap-2 text-micro text-muted">
          <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={14} /></span>
          {t("تفتح اللوحة مع التسجيل، ويكتب فيها سبب أي رفض لا رمزه.")}
        </p>
      </div>
    </div>
  );
}

function CheckIcon() {
  return (
    <svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="3.4" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 12.5l5 5L20 6.5" />
    </svg>
  );
}
