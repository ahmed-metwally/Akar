import { InfoIcon, SealIcon } from "./icons";
import { STEPS } from "./HowItWorks";

/**
 * لوحةُ متابعة حالة العقار — نموذجٌ توضيحيٌّ على الرئيسية.
 *
 * ═══ ولمَ موسومةٌ «نموذجٌ توضيحي» ═══
 *
 * الحالاتُ الثماني حقيقيةٌ في النظام: هي خطواتُ `HowItWorks` نفسُها، تُقرأ من
 * مصدرٍ واحدٍ فلو تغيّر ترتيبُها تغيّر هنا. **واللوحةُ التي يراها المالكُ لحسابه
 * لم تُفتح بعد** — التسجيلُ نفسُه «قيدَ الإعداد» في `/account`.
 *
 * فعرضُها بلا وسمٍ يجعل الزائرَ يبحث عن شاشةٍ لا يجدها، ويظنُّ أنه أخطأ هو.
 * والوسمُ يكلّف كلمتين ويشتري الصدق.
 *
 * ═══ والترتيبُ معكوسٌ عن المرجع ═══
 *
 * في المرجع تطفو بطاقةُ الحدث أعلى اليسار والقائمةُ أسفل اليمين. والصفحةُ RTL،
 * فطفت البطاقةُ في جهة البداية (اليمين) والقائمةُ في جهة النهاية — وإلا بدأت
 * العينُ من الزاوية الخطأ.
 *
 * وتسقط الطفوُ دون `md`: بطاقتان متراكبتان في عرض الهاتف تُخفي إحداهما الأخرى.
 */

/** الخطوةُ الجارية في النموذج: مراجعةُ الإعلان — وما قبلَها مُنجَز. */
const CURRENT = 5;

export function StatusTracker() {
  return (
    <div className="relative">
      {/* لوحٌ بنفسجيٌّ باهتٌ خلف البطاقتين — عمقٌ بلا ظلٍّ ثقيل. */}
      <span
        className="pointer-events-none absolute inset-x-6 bottom-4 top-16 -z-10 rounded-[28px] bg-brand-wash/70"
        aria-hidden="true"
      />

      {/* ═══ بطاقةُ آخرِ حدث ═══ */}
      <div className="relative z-10 rounded-[16px] border border-hair/70 bg-paper p-4 shadow-[0_18px_40px_-24px_rgb(17_24_39/0.5)] md:absolute md:-top-6 md:end-0 md:w-[62%]">
        <p className="flex items-center gap-2.5 font-display font-bold text-brand-deep">
          <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-brand-wash text-brand" aria-hidden="true">
            <SealIcon size={18} />
          </span>
          موافقةُ المالك
        </p>
        <p className="mt-2 ps-[3.125rem] text-small text-teal">تمّ التأكيدُ برمز تحقّق.</p>
        <p className="mt-1 ps-[3.125rem] text-small font-semibold text-brand-deep underline underline-offset-4">
          عرضُ الإعلان
        </p>

        {/* الخيطُ الواصل: من الحدث المُنجَز إلى الذي لم يأتِ بعد. */}
        <span className="my-2 ms-[1.125rem] block h-6 w-px bg-brand-soft/60" aria-hidden="true" />

        <p className="flex items-center gap-2.5 font-display font-bold text-faint">
          <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-panel text-faint" aria-hidden="true">
            <SealIcon size={18} />
          </span>
          نشرُ الإعلان
        </p>
      </div>

      {/* ═══ قائمةُ الحالات ═══ */}
      <div className="relative mt-5 rounded-[18px] border border-hair/70 bg-paper p-5 shadow-[0_22px_52px_-32px_rgb(17_24_39/0.45)] md:mt-0 md:ms-0 md:me-auto md:w-[72%] md:pt-24">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-[1.0625rem] font-bold text-title">
            تابِع حالةَ عقارك
          </h3>
          <span className="rounded-full bg-panel px-3 py-1 text-micro font-semibold text-muted">
            نموذجٌ توضيحي
          </span>
        </div>

        <ol>
          {STEPS.map((s) => {
            const done = s.n < CURRENT;
            const now = s.n === CURRENT;
            return (
              <li
                key={s.n}
                className={[
                  "flex items-center gap-3 rounded-[10px] px-3 py-2 text-small",
                  now ? "bg-brand-wash font-bold text-brand-deep" : done ? "text-ink" : "text-faint",
                ].join(" ")}
              >
                <span className="shrink-0" aria-hidden="true">
                  {done || now ? (
                    <CheckCheckIcon className={done ? "text-teal" : "text-brand"} />
                  ) : (
                    <span className="block size-[18px] rounded-full border-2 border-edge" />
                  )}
                </span>
                {s.t}
                {/* **الحالةُ مكتوبةٌ لا ملوّنةٌ وحدَها**: اللونُ وحدَه لا يحمل
                    معنىً لمن لا يميّزه، ولا لقارئ الشاشة. */}
                <span className="ms-auto shrink-0 text-micro font-semibold">
                  {done ? "تمّ" : now ? "جارٍ الآن" : "لم يبدأ"}
                </span>
              </li>
            );
          })}
        </ol>

        <p className="mt-4 flex items-start gap-2 text-micro text-muted">
          <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={14} /></span>
          تُفتح اللوحةُ مع التسجيل، ويُكتب فيها سببُ أيِّ رفضٍ لا رمزُه.
        </p>
      </div>
    </div>
  );
}

/** علامةُ الإنجاز المزدوجة من المرجع. محليةٌ هنا لأنها لا تُستعمل غيرَه. */
function CheckCheckIcon({ className = "" }: { className?: string }) {
  return (
    <svg
      width="18" height="18" viewBox="0 0 24 24" fill="none"
      stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round"
      className={className} aria-hidden="true"
    >
      <path d="M1.5 12.5l4 4 8-9" />
      <path d="M9 16.5l1.5 1.5 10-11" />
    </svg>
  );
}
