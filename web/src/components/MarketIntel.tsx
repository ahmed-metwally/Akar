"use client";

import { AreaIcon, ClockIcon, InfoIcon, ScaleIcon, TagIcon } from "./icons";
import { useReveal } from "./useReveal";
import { useT } from "@/lib/i18n/client";

/**
 * لوحةُ «ذكاء السوق العقاري» — MELK-0041، معروضةً بمؤشّراتٍ لا بقائمةِ عناوين.
 *
 * ═══ ولمَ أرقامٌ افتراضيةٌ أصلاً ═══
 *
 * لا بيانات. والقسمُ يبيع قدرةً تحليلية، وقائمةُ عناوينَ («مؤشّر الأسعار»،
 * «التحليل الجغرافي») لا تُري أحداً كيف تبدو. فالنموذجُ يُظهر الشكلَ ويقول
 * صراحةً إنه شكلٌ — وهذا نصُّ مالك المنتج نفسِه في MELK-0041: «نموذج توضيحي»
 * و«بيانات افتراضية لتوضيح شكل المؤشّر، وليست أسعاراً فعلية».
 *
 * **والوسمُ على كلِّ لوحٍ لا على القسم وحدَه**: اللوحُ يُقتطع ويُشارَك وحدَه.
 *
 * ═══ واللوحةُ تسلسليةٌ لا تصنيفية ═══
 *
 * كلُّ رسمٍ هنا سلسلةٌ واحدة: مقدارٌ يُقارَن، لا هوياتٌ تُميَّز. فاللونُ صبغةٌ
 * واحدةٌ تفتَح مع الإضاءة (`color-mix` نحو سطح اللوح، فيتبع الوضعَ الداكنَ من
 * تلقائه)، والترتيبُ تصاعديٌّ بحكم البناء. وفحوصُ التمييز بين الألوان
 * التصنيفية لا تنطبق على هذا الشكل — والبيانُ مكتوبٌ عند كلِّ عمودٍ على كلِّ
 * حال، فلا يحمل اللونُ وحدَه معنىً.
 *
 * ═══ والحركةُ تبدأ حين تُرى، ولا تُخفي شيئاً من الخادم ═══
 *
 * الأعمدةُ تنمو والخطُّ يُرسَم عند الظهور. و`armed` يبقى مُطفأً في تصيير
 * الخادم فتُسلَّم الأعمدةُ بأطوالها كاملةً — انظر `useReveal`.
 */

/** درجاتُ الصبغة الواحدة: مزجٌ نحو سطح اللوح لا نحو الأبيض، ليتبع الوضعَ الداكن. */
const S = (p: number) =>
  `color-mix(in oklab, var(--color-brand) ${p}%, var(--color-paper))`;

const ar = (n: number) => n.toLocaleString("en-US");

/** اتجاهُ سعر المتر — ستّةُ أشهر، بالآلاف. */
const TREND = [16.2, 16.6, 16.9, 17.6, 18.2, 18.8];
const MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو"];
/** امتدادُ التنبّؤ — يبدأ من آخر نقطةٍ مرصودةٍ فلا تنفصل القطعتان. */
const FORECAST = [18.8, 19.2, 19.7];
const FMONTHS = ["يوليو", "أغسطس"];

/** مقارنةُ المناطق — سعرُ المتر. */
const AREAS = [
  { t: "الزقازيق", v: 18500 },
  { t: "منيا القمح", v: 16200 },
  { t: "بلبيس", v: 14800 },
  { t: "أبو كبير", v: 12400 },
];

export function MarketIntel() {
  const { t, locale } = useT();
  const pct = locale === "en" ? "%" : "٪";
  const { ref, shown, armed } = useReveal<HTMLDivElement>();
  const go = !armed || shown; // ظاهرٌ ما لم يُسلَّح

  return (
    <div ref={ref}>
      <div className="grid gap-4 lg:grid-cols-3">
        {/* ═══ 1 · مؤشّرُ الأسعار — بطاقةُ رقم ═══ */}
        <Tile icon={<TagIcon size={18} />} title={t("مؤشر الأسعار")} note={t("الزقازيق · متوسط سعر المتر المعروض")}>
          <p className="flex items-baseline gap-2">
            {/* أرقامٌ متناسبةٌ لا جدولية: الرقمُ الكبيرُ المفرد يبدو مفكّكاً
                بعرضِ خانةٍ موحّد. */}
            <span className="font-display text-[2rem] leading-none font-bold text-title">
              {ar(18500)}
            </span>
            <span className="text-small text-muted">{t("ج.م / م²")}</span>
          </p>
          {/* الاتجاهُ محايدُ اللون: الصعودُ خيرٌ للبائع شرٌّ للمشتري، فلا
              يُصبَغ بالأخضر ولا بالأحمر — والسهمُ يحمل المعنى لا اللون. */}
          <p className="mt-1.5 flex items-center gap-1.5 text-small font-semibold text-ink">
            <span aria-hidden="true">▲</span> {ar(12)}{pct}
            <span className="font-normal text-faint">{t("خلال عام")}</span>
          </p>
          <Spark values={TREND} go={go} />
        </Tile>

        {/* ═══ 2 · اتجاهُ الأسعار — خطٌّ بسلسلةٍ واحدة، فلا مفتاحَ ألوان ═══ */}
        <Tile icon={<ClockIcon size={18} />} title={t("اتجاه الأسعار والتنبؤ")} note={t("ستة أشهر مرصودة وشهران متوقعان · ألف جنيه للمتر")} wide>
          <TrendLine go={go} />
        </Tile>

        {/* ═══ 3 · التحليلُ الجغرافي — أعمدةٌ مرتّبة، صبغةٌ واحدة ═══ */}
        <Tile icon={<AreaIcon size={18} />} title={t("التحليل الجغرافي")} note={t("سعر المتر في مراكز متجاورة")}>
          <ul className="mt-3 grid gap-2.5">
            {AREAS.map((a, i) => {
              const share = (a.v / AREAS[0]!.v) * 100;
              return (
                <li key={a.t} className="grid grid-cols-[5.5rem_1fr_auto] items-center gap-2">
                  <span className="truncate text-micro text-muted">{t(a.t)}</span>
                  <span className="h-3.5 overflow-hidden rounded-e-[4px] bg-panel">
                    <span
                      className="block h-full rounded-e-[4px]"
                      style={{
                        width: go ? `${share}%` : 0,
                        background: S(100 - i * 18),
                        transition: "width .9s cubic-bezier(.22,.9,.3,1)",
                        transitionDelay: `${i * 90}ms`,
                      }}
                    />
                  </span>
                  <span className="text-micro font-semibold text-ink tabular-nums">{ar(a.v)}</span>
                </li>
              );
            })}
          </ul>
        </Tile>

        {/* ═══ 4 · مؤشّراتُ السوق — مقياسان، لكلٍّ سقفُه ═══ */}
        <Tile icon={<ScaleIcon size={18} />} title={t("مؤشرات السوق")} note={t("العرض والطلب هذا الشهر")}>
          <Meter label={t("إعلانات جديدة")} value={128} cap={200} unit={t("إعلان")} go={go} delay={0} />
          <Meter label={t("استفسارات لكل إعلان")} value={6.4} cap={10} unit={t("استفسار")} go={go} delay={120} />
        </Tile>

        {/* ═══ 5 · تقييمُ العقار — نطاقٌ وعلامة ═══ */}
        <Tile icon={<ScaleIcon size={18} />} title={t("تقييم العقار")} note={t("نطاق السعر العادل لوحدة مماثلة")}>
          <FairRange go={go} />
        </Tile>

        {/* ═══ 6 · مؤشّرُ السيولة ═══ */}
        {/* **يملأ الصفَّ كلَّه**: ستّةُ ألواحٍ أحدُها بعرض اثنين تترك في شبكةٍ
            ثلاثيةٍ خانتين خاويتين في آخر صفّ — رأيتُهما في المتصفّح. */}
        <Tile icon={<ClockIcon size={18} />} title={t("مؤشر السيولة")} note={t("متوسط مدة بقاء الإعلان حتى البيع")} full>
          <div className="mt-1 flex flex-wrap items-center gap-x-8 gap-y-2">
            <p className="flex items-baseline gap-2">
              <span className="font-display text-[2rem] leading-none font-bold text-title">{ar(42)}</span>
              <span className="text-small text-muted">{t("يوما")}</span>
            </p>
            <div className="min-w-[14rem] flex-1">
              <Meter label={t("مقارنة بالمركز كله")} value={42} cap={90} unit={t("يوم")} go={go} delay={60} />
            </div>
          </div>
        </Tile>
      </div>

      <p className="mt-5 flex items-start gap-2 text-micro text-muted">
        <span className="mt-0.5 shrink-0 text-brand" aria-hidden="true"><InfoIcon size={15} /></span>
        {t("لا يعرض متوسط أسعار الإعلانات على أنه متوسط أسعار البيع الفعلي — والفرق بينهما مكتوب في قرار المنصة.")}
      </p>
    </div>
  );
}

/* ═══════════════ القطع ═══════════════ */

function Tile({
  icon, title, note, wide = false, full = false, children,
}: {
  icon: React.ReactNode; title: string; note: string; wide?: boolean; full?: boolean; children: React.ReactNode;
}) {
  const { t } = useT();
  const span = full ? "lg:col-span-3" : wide ? "lg:col-span-2" : "";
  return (
    <figure className={`m-0 rounded-[14px] border border-hair/70 bg-paper p-4 ${span}`}>
      <figcaption className="mb-2 flex items-start justify-between gap-2">
        <span>
          <span className="flex items-center gap-2 font-semibold text-title">
            <span className="text-brand" aria-hidden="true">{icon}</span>
            {title}
          </span>
          <span className="mt-0.5 block text-micro text-faint">{note}</span>
        </span>
        {/* الوسمُ على كلِّ لوحٍ لا على القسم وحدَه: اللوحُ يُقتطع ويُشارَك وحدَه. */}
        <span className="shrink-0 rounded-full bg-panel px-2 py-0.5 text-[10px] font-semibold text-muted">
          {t("افتراضي")}
        </span>
      </figcaption>
      {children}
    </figure>
  );
}

/** خطٌّ مصغَّرٌ بلا محاور: آخرُ قطعةٍ بلون الفعل وما قبلها باهت. */
function Spark({ values, go }: { values: readonly number[]; go: boolean }) {
  const W = 180, H = 36, lo = Math.min(...values), hi = Math.max(...values);
  const x = (i: number) => (i / (values.length - 1)) * W;
  const y = (v: number) => H - 3 - ((v - lo) / (hi - lo || 1)) * (H - 6);
  const d = values.map((v, i) => `${i ? "L" : "M"}${x(i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="mt-3 block h-9 w-full" aria-hidden="true">
      <path d={d} fill="none" stroke={S(32)} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
        style={{ strokeDasharray: 420, strokeDashoffset: go ? 0 : 420, transition: "stroke-dashoffset 1.1s ease-out" }} />
      <circle cx={x(values.length - 1)} cy={y(values[values.length - 1]!)} r={4}
        fill="var(--color-brand)" stroke="var(--color-paper)" strokeWidth={2}
        style={{ opacity: go ? 1 : 0, transition: "opacity .4s ease .9s" }} />
    </svg>
  );
}

function TrendLine({ go }: { go: boolean }) {
  const { t } = useT();
  const W = 420, H = 150, P = { t: 10, r: 46, b: 22, l: 10 };
  const lo = 15.5, hi = 20.2;
  const y = (v: number) => P.t + (1 - (v - lo) / (hi - lo)) * (H - P.t - P.b);
  const N = TREND.length + FORECAST.length - 1;              // الأخيرةُ مشتركة
  const xi = (i: number) => P.l + (i / (N - 1)) * (W - P.l - P.r);
  const line = TREND.map((v, i) => `${i ? "L" : "M"}${xi(i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  const area = `${line}L${xi(TREND.length - 1).toFixed(1)} ${H - P.b}L${xi(0).toFixed(1)} ${H - P.b}Z`;
  const fore = FORECAST.map((v, i) => `${i ? "L" : "M"}${xi(TREND.length - 1 + i).toFixed(1)} ${y(v).toFixed(1)}`).join("");
  const last = FORECAST[FORECAST.length - 1]!;
  return (
    <>
      <svg viewBox={`0 0 ${W} ${H}`} className="mt-1 block h-auto w-full" role="img"
        aria-label={t("اتجاه سعر المتر: ستة أشهر مرصودة من 16.2 إلى 18.8 ألف جنيه، وشهران متوقعان حتى 19.7")}>
        {/* شبكةٌ شعريةٌ منحسرة، صلبةٌ لا متقطّعة */}
        {[16, 17, 18, 19].map((t) => (
          <g key={t}>
            <line x1={P.l} x2={W - P.r} y1={y(t)} y2={y(t)} stroke="var(--color-hair)" strokeWidth={1} />
            <text x={W - P.r + 6} y={y(t) + 4} fontSize={10} fill="var(--color-faint)" className="tabular-nums">
              {ar(t)}
            </text>
          </g>
        ))}
        <path d={area} fill="var(--color-brand)" fillOpacity={0.1}
          style={{ opacity: go ? 1 : 0, transition: "opacity .7s ease .5s" }} />
        <path d={line} fill="none" stroke="var(--color-brand)" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round"
          style={{ strokeDasharray: 900, strokeDashoffset: go ? 0 : 900, transition: "stroke-dashoffset 1.3s ease-out" }} />
        {/* **التنبّؤُ متقطّعٌ لا مصمت**: الخطُّ المتّصل يقول «قِيس»، والمتقطّعُ
            يقول «قُدِّر» — وفرقُهما أهمُّ ما في هذا اللوح. */}
        <path d={fore} fill="none" stroke="var(--color-brand)" strokeWidth={2} strokeDasharray="5 4"
          strokeLinecap="round" strokeOpacity={0.75}
          style={{ opacity: go ? 1 : 0, transition: "opacity .5s ease 1.2s" }} />
        <circle cx={xi(N - 1)} cy={y(last)} r={4.5} fill="var(--color-paper)"
          stroke="var(--color-brand)" strokeWidth={2.5}
          style={{ opacity: go ? 1 : 0, transition: "opacity .4s ease 1.4s" }} />
        <text x={xi(N - 1)} y={y(last) - 10} fontSize={10} textAnchor="middle"
          fill="var(--color-muted)" style={{ opacity: go ? 1 : 0, transition: "opacity .4s ease 1.5s" }}>
          {t("متوقع")}
        </text>
        {[...MONTHS, ...FMONTHS].map((m, i) => (
          <text key={m} x={xi(i)} y={H - 6} fontSize={10} textAnchor="middle"
            fill="var(--color-faint)" fillOpacity={i >= MONTHS.length ? 0.65 : 1}>{t(m)}</text>
        ))}
      </svg>
      {/* بديلٌ نصيٌّ: الرسمُ وحدَه لا يكفي قارئَ الشاشة. */}
      <table className="sr-only">
        <caption>{t("اتجاه سعر المتر (ألف جنيه) — بيانات افتراضية")}</caption>
        <tbody>
          {MONTHS.map((m, i) => (
            <tr key={m}><th scope="row">{t(m)}</th><td>{ar(TREND[i]!)}</td></tr>
          ))}
          {FMONTHS.map((m, i) => (
            <tr key={m}><th scope="row">{t("{m} (متوقع)", { m: t(m) })}</th><td>{ar(FORECAST[i + 1]!)}</td></tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

/** مقياسٌ بمسارٍ من الصبغة نفسِها — فالحالةُ تُقرأ على طول الشريط. */
function Meter({
  label, value, cap, unit, go, delay,
}: { label: string; value: number; cap: number; unit: string; go: boolean; delay: number }) {
  const pct = Math.min(100, (value / cap) * 100);
  return (
    <div className="mt-3">
      <p className="flex items-baseline justify-between gap-2 text-micro">
        <span className="text-muted">{label}</span>
        <span className="font-semibold text-ink tabular-nums">
          {ar(value)} <span className="font-normal text-faint">{unit}</span>
        </span>
      </p>
      <span className="mt-1.5 block h-2.5 overflow-hidden rounded-full" style={{ background: S(14) }}>
        <span
          className="block h-full rounded-full"
          style={{
            width: go ? `${pct}%` : 0,
            background: "var(--color-brand)",
            transition: "width .9s cubic-bezier(.22,.9,.3,1)",
            transitionDelay: `${delay}ms`,
          }}
        />
      </span>
    </div>
  );
}

/** نطاقُ السعر العادل وعلامةُ السعر المطلوب عليه. */
function FairRange({ go }: { go: boolean }) {
  const { t } = useT();
  const lo = 1.6, hi = 2.1, asked = 2.4, min = 1.2, max = 2.8;
  const p = (v: number) => ((v - min) / (max - min)) * 100;
  return (
    <div className="mt-4">
      <div className="relative h-10">
        {/* **المحورُ من اليسار لليمين** كالمحور الزمنيِّ في اللوح المجاور،
            وإن كانت الصفحةُ RTL: مقياسٌ عدديٌّ معكوسٌ بجوار مقياسٍ غيرِ معكوسٍ
            يُقرأ خطأً. ولذلك `left` فيزيائيٌّ لا `inset-inline-start`. */}
        <span className="absolute inset-x-0 top-4 block h-2.5 rounded-full" style={{ background: S(12) }} />
        <span
          className="absolute top-4 block h-2.5 rounded-full"
          style={{
            left: `${p(lo)}%`,
            width: go ? `${p(hi) - p(lo)}%` : 0,
            background: S(55),
            transition: "width .9s cubic-bezier(.22,.9,.3,1)",
          }}
        />
        {/* العلامةُ خارج النطاق — والنصُّ يقولها، لا اللون وحدَه. */}
        <span
          className="absolute top-2 block h-7 w-[3px] rounded-full bg-brand"
          style={{ left: `${p(asked)}%`, opacity: go ? 1 : 0, transition: "opacity .4s ease .7s" }}
          aria-hidden="true"
        />
      </div>
      <p className="flex items-baseline justify-between text-micro text-muted" dir="ltr">
        <span className="text-start">{t("النطاق العادل")} <span className="font-semibold text-ink tabular-nums">{t("١٫٦–٢٫١ م")}</span></span>
        <span className="text-end">{t("المطلوب")} <span className="font-semibold text-ink tabular-nums">{t("٢٫٤ م")}</span></span>
      </p>
      <p className="mt-2 text-micro font-semibold text-brand-deep">{t("أعلى من نطاق السوق بنحو ١٥٪.")}</p>
    </div>
  );
}
