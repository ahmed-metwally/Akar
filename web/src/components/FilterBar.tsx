"use client";

import { useEffect, useRef } from "react";
import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { formatPrice, purposeLabel } from "@/lib/display";
import {
  AREA_STEPS,
  COUNT_STEPS,
  FINISHING_KINDS,
  PRICE_STEPS,
  PROPERTY_TYPES,
} from "@/lib/search-filters";
import { useT } from "@/lib/i18n/client";
import type { T } from "@/lib/i18n/translate";
import { AreaPicker } from "./AreaPicker";
import { ChevronIcon, SearchIcon } from "./icons";

const SORTS = [
  { value: "newest", label: "الأحدث نشرا" },
  { value: "price_asc", label: "الأقل سعرا" },
  { value: "price_desc", label: "الأعلى سعرا" },
  // صارا ممكنين بإسقاط المساحة على الإعلان: كان الفرزُ بها يستلزم قراءةَ كلِّ
  // المطابق من المخططين ثم فرزَه في الذاكرة، فيسقط الترقيم.
  { value: "area_desc", label: "الأكبر مساحة" },
  { value: "area_asc", label: "الأصغر مساحة" },
] as const;

export type FilterState = {
  q?: string;
  purpose: Purpose;
  /** معرّفُ المحافظة المختارة. */
  governorate?: string;
  /** معرّفُ العقدة المُرشَّح بها: المركزُ إن اختير، وإلا المحافظة. */
  areaId?: string;
  type?: string;
  minPrice?: string;
  maxPrice?: string;
  section?: string;
  minRooms?: string;
  minBathrooms?: string;
  finishing?: string;
  minArea?: string;
  maxArea?: string;
  sort?: string;
};

/* ═══════════ الشريحة ═══════════ */

/**
 * شريحةٌ تفتح لوحةً صغيرة.
 *
 * **وهي `details` لا زرٌّ وحالة، وهذا هو بيت القصيد.** اللوحةُ المبنيةُ على
 * حالةِ React تُغلَق في أول رسمٍ من الخادم، فحقولُها لا تصل المتصفّحَ أصلاً
 * إن لم تعمل جافاسكربت — ويبقى للباحث صندوقُ النصّ وحدَه. و`details` يفتح
 * ويُغلق بالمتصفّح نفسِه، فالنموذجُ كاملٌ في كل الأحوال، والحقولُ **موجودةٌ
 * دائماً في الـ DOM** فتُرسَل سواء كانت اللوحةُ مفتوحةً أم مطويّة.
 *
 * وما تضيفه جافاسكربت ثلاثةٌ تُسهِّل ولا يقوم عليها شيء: الإغلاقُ بـEscape،
 * والإغلاقُ بالنقر خارجها، وألّا تُفتح شريحتان معاً.
 */
function Chip({
  id,
  label,
  summary,
  active,
  children,
}: {
  id: string;
  label: string;
  summary?: string;
  active: boolean;
  children: React.ReactNode;
}) {
  return (
    <details className={active ? "chip chip--on" : "chip"} data-chip={id}>
      <summary className="chip__face">
        <span className="chip__label">{active && summary ? summary : label}</span>
        <ChevronIcon />
      </summary>
      <div className="chip__panel" role="group" aria-label={label}>
        {children}
      </div>
    </details>
  );
}

/** لوحةُ نطاق: قائمتان جاهزتان وحقلان حرّان. */
function RangePanel({
  title,
  nameLow,
  nameHigh,
  low,
  high,
  steps,
  unit,
}: {
  title: string;
  nameLow: string;
  nameHigh: string;
  low?: string;
  high?: string;
  steps: readonly { value: string; label: string }[];
  unit: string;
}) {
  const { t } = useT();
  return (
    <div className="range">
      <p className="range__title">{title}</p>

      <div className="range__boxes">
        <label className="range__box">
          <span className="range__cap">{t("الحد الأدنى")}</span>
          <input
            name={nameLow}
            type="number"
            min={0}
            inputMode="numeric"
            defaultValue={low ?? ""}
            placeholder={t("الحد الأدنى")}
            className="range__input"
          />
        </label>
        <span className="range__dash" aria-hidden="true">—</span>
        <label className="range__box">
          <span className="range__cap">{t("الحد الأقصى")}</span>
          <input
            name={nameHigh}
            type="number"
            min={0}
            inputMode="numeric"
            defaultValue={high ?? ""}
            placeholder={t("الحد الأقصى")}
            className="range__input"
          />
        </label>
      </div>

      {/*
        القائمتان تُسرِّعان الشائع. **وهما أزرارٌ تملأ الحقلَ أعلاه، لا حقلٌ
        ثالث**: قائمةٌ لها قيمةٌ خاصة بها تجعل للحدّ مصدرين، فيختلفان ولا يعرف
        الباحثُ أيُّهما سيُرسَل.
      */}
      <div className="range__lists">
        <ul className="range__list" aria-label={t("قيم جاهزة لـ{title} — الحد الأدنى", { title })}>
          {steps.map((s) => (
            <li key={s.value}>
              <button type="button" className="range__step" data-fill={nameLow} value={s.value}>
                {t(s.label)}
              </button>
            </li>
          ))}
        </ul>
        <ul className="range__list" aria-label={t("قيم جاهزة لـ{title} — الحد الأقصى", { title })}>
          {steps.map((s) => (
            <li key={s.value}>
              <button type="button" className="range__step" data-fill={nameHigh} value={s.value}>
                {t(s.label)}
              </button>
            </li>
          ))}
        </ul>
      </div>

      <p className="range__unit">{unit}</p>
      <button type="submit" className="btn btn--sm range__apply">{t("تطبيق")}</button>
    </div>
  );
}

/** أزرارُ عددٍ: «‎+3‎» تعني ثلاثاً فأكثر. */
function CountRow({
  title,
  caption,
  name,
  value,
}: {
  title: string;
  caption: string;
  name: string;
  value?: string;
}) {
  const { t } = useT();
  return (
    <fieldset className="counts">
      <legend className="counts__title">{title}</legend>
      <p className="counts__cap">{caption}</p>
      <div className="counts__row">
        {COUNT_STEPS.map((n) => {
          const chosen = String(n) === (value ?? "");
          return (
            <label key={n} className={chosen ? "counts__opt counts__opt--on" : "counts__opt"}>
              <input
                className="visually-hidden"
                type="radio"
                name={name}
                value={n}
                defaultChecked={chosen}
              />
              +{n}
            </label>
          );
        })}
        {/*
          **ومسحُ الاختيار ممكن.** زرُّ راديو لا يُلغى بالنقر عليه ثانيةً، فبغير
          هذا الخيار يبقى الباحثُ حبيسَ «‎+1‎» حتى يمسح البحثَ كلَّه.

          و`--any` ثابتٌ لا يُستبدَل بـ`--on`: الأولُ يقول **أين** يقع الزرّ
          (صفٌّ كامل تحت الستة)، والثاني يقول **أنه مختار**. وكان أحدُهما يحلّ
          محلّ الآخر، فحين لا اختيارَ يفقد الزرُّ امتدادَه ويصير سابعَ خلايا
          شبكةٍ من ستّ — فينزل إلى صفٍّ ثانٍ بعرضِ سُدس ولا تكاد تراه عين.
        */}
        <label
          className={
            value ? "counts__opt counts__opt--any" : "counts__opt counts__opt--any counts__opt--on"
          }
        >
          <input
            className="visually-hidden"
            type="radio"
            name={name}
            value=""
            defaultChecked={!value}
          />
          {t("أي عدد")}
        </label>
      </div>
    </fieldset>
  );
}

/* ═══════════ الشريط ═══════════ */

/**
 * **سطحُ التصفية الوحيد في صفحة النتائج.**
 *
 * وكانت المرشِّحاتُ في القائمة الجانبية ومعها شريطُ الواجهة، فظهر السطحان على
 * شاشةٍ واحدة يسألان الأسئلة نفسها — ولا يعرف الزائرُ أيُّهما يعمل ولا
 * أيُّهما يَصدُق إن اختلفا. فصار واحداً فوق النتائج، والجانبيةُ للتنقّل وحدَه.
 *
 * **ولا شريحةَ «إطلالة» ولا «الدفع» ولا «وسائل الراحة»**، وهي في المنصات التي
 * تبيع للمطوّرين. لا بياناتِ لها عندنا، وMELK-0012 يضع صفاتِ شريحة المطوّرين
 * في فهرسٍ ثانٍ منفصل — وشريحةٌ تفتح على فراغٍ أسوأ من غيابها.
 */
export function FilterBar({
  state,
  governorates,
  markazes,
}: {
  state: FilterState;
  governorates: readonly AreaNode[];
  /** أبناءُ المحافظة المختارة. فارغةٌ حين لا محافظةَ بعد. */
  markazes: readonly AreaNode[];
}) {
  const { t, locale, href } = useT();
  const form = useRef<HTMLFormElement>(null);

  // ثلاثةُ تحسيناتٍ لا يقوم عليها شيء — انظر تعليقَ `Chip`.
  useEffect(() => {
    const root = form.current;
    if (!root) return;

    const panels = () => Array.from(root.querySelectorAll<HTMLDetailsElement>("details.chip"));

    function closeAll(except?: Element) {
      for (const d of panels()) if (d !== except) d.open = false;
    }

    function onToggle(event: Event) {
      const target = event.target as HTMLDetailsElement;
      if (target.open) closeAll(target);
    }

    function onKey(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      const open = panels().find((d) => d.open);
      if (!open) return;
      open.open = false;
      // والتركيزُ يعود إلى الشريحة: من أغلق بلوحة المفاتيح لا يجد المؤشّرَ في
      // أول الصفحة.
      open.querySelector<HTMLElement>("summary")?.focus();
    }

    function onPointer(event: MouseEvent) {
      const inside = (event.target as Element | null)?.closest?.("details.chip");
      if (!inside) closeAll();
    }

    // `toggle` لا يصعد، فيُربط على كل لوحةٍ لا على الجذر.
    const all = panels();
    for (const d of all) d.addEventListener("toggle", onToggle);
    document.addEventListener("keydown", onKey);
    document.addEventListener("click", onPointer);
    return () => {
      for (const d of all) d.removeEventListener("toggle", onToggle);
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("click", onPointer);
    };
  }, []);

  // أزرارُ القيم الجاهزة تملأ حقلَ النطاق. وبلا جافاسكربت تبقى بلا أثر،
  // والحقلان الحرّان هما الطريقَ — ولذلك هما أولاً في اللوحة لا بعدها.
  useEffect(() => {
    const root = form.current;
    if (!root) return;
    function onFill(event: MouseEvent) {
      const button = (event.target as Element | null)?.closest?.<HTMLButtonElement>("[data-fill]");
      if (!button || !root) return;
      const field = root.querySelector<HTMLInputElement>(`input[name="${button.dataset.fill}"]`);
      if (field) field.value = button.value;
    }
    root.addEventListener("click", onFill);
    return () => root.removeEventListener("click", onFill);
  }, []);

  const priceSummary = rangeSummary(t, state.minPrice, state.maxPrice, (n) => formatPrice(n));
  const areaSummary = rangeSummary(t, state.minArea, state.maxArea, (n) => `${n} ${t("م²")}`);
  const roomsSummary = [
    state.minRooms ? t("+{n} غرف", { n: state.minRooms }) : "",
    state.minBathrooms ? t("+{n} حمام", { n: state.minBathrooms }) : "",
  ]
    .filter(Boolean)
    .join(" · ");
  const finishingKey = FINISHING_KINDS.find((f) => f.value === state.finishing)?.label;
  const finishingLabel = finishingKey ? t(finishingKey) : undefined;
  const typeKey = PROPERTY_TYPES.find((p) => p.value === state.type)?.label;
  const typeLabel = typeKey ? t(typeKey) : undefined;
  const placeName = (node: AreaNode | undefined) =>
    node ? (locale === "en" ? node.name_en : node.name_ar) : undefined;

  // **اسمُ العقدة لا معرّفُها** على الشريحة: `EG1305` لا يقول للباحث شيئاً.
  // ويُبحث في المركز أولاً لأنه الأدقّ، ثم المحافظة.
  const placeSummary =
    placeName(markazes.find((m) => m.id === state.areaId)) ??
    placeName(governorates.find((g) => g.id === state.governorate));
  const sortKey = SORTS.find((s) => s.value === (state.sort ?? "newest"))?.label;
  const sortLabel = sortKey ? t(sortKey) : undefined;

  return (
    <form className="filterbar" action={href("/listings")} method="get" role="search" ref={form}>
      {/* **القسمُ يُحمَل مع كلِّ ترشيح.** النموذجُ يُرسل حقولَه وحدَها، فبغير
          هذا الحقل يعود الباحثُ إلى قسم الملّاك عند أول ضغطةِ «ابحث» وهو في
          قسم الكمبوندات — انتقالٌ لا يطلبه ولا يراه سبباً. */}
      {state.section ? (
        <input type="hidden" name="section" value={state.section} />
      ) : null}
      <div className="filterbar__top">
        <div className="filterbar__search">
          <span className="filterbar__icon"><SearchIcon /></span>
          <label className="visually-hidden" htmlFor="q">
            {t("ابحث برقم الإعلان أو باسم المركز")}
          </label>
          {/*
            صندوقٌ واحدٌ حرّ: الباحثُ يكتب ما يعرفه لا ما نُصنّفه — رقمَ إعلانٍ
            سمعه في التليفون، أو اسمَ مركز. والرقمُ يُميَّز بشكله.
          */}
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={state.q ?? ""}
            placeholder={t("رقم الإعلان أو اسم المركز")}
            className="filterbar__input"
          />
        </div>

        <div className="seg seg--inline">
          {(["sale", "rent"] as const).map((option) => (
            <label
              key={option}
              className={option === state.purpose ? "seg__opt seg__opt--on" : "seg__opt"}
            >
              <input
                className="visually-hidden"
                type="radio"
                name="purpose"
                value={option}
                defaultChecked={option === state.purpose}
              />
              {t(purposeLabel(option))}
            </label>
          ))}
        </div>

        <button type="submit" className="btn btn--lg filterbar__go">
          <SearchIcon />
          {t("بحث")}
        </button>
      </div>

      <div className="filterbar__chips">
        <Chip id="price" label={t("السعر")} summary={priceSummary} active={!!priceSummary}>
          <RangePanel
            title={t("نطاق السعر")}
            nameLow="min_price"
            nameHigh="max_price"
            low={state.minPrice}
            high={state.maxPrice}
            steps={PRICE_STEPS}
            unit={t("بالجنيه المصري")}
          />
        </Chip>

        <Chip
          id="rooms"
          label={t("غرف النوم والحمامات")}
          summary={roomsSummary}
          active={!!roomsSummary}
        >
          <div className="panelstack">
            <CountRow
              title={t("عدد غرف النوم")}
              caption={t("غرف النوم — والرقم أقل عدد لا عددا بعينه.")}
              name="min_rooms"
              value={state.minRooms}
            />
            <CountRow
              title={t("عدد الحمامات")}
              caption={t("الحمامات")}
              name="min_bathrooms"
              value={state.minBathrooms}
            />
            <button type="submit" className="btn btn--sm">{t("تطبيق")}</button>
          </div>
        </Chip>

        <Chip id="area" label={t("المساحة (م²)")} summary={areaSummary} active={!!areaSummary}>
          <RangePanel
            title={t("نطاق المساحة")}
            nameLow="min_area"
            nameHigh="max_area"
            low={state.minArea}
            high={state.maxArea}
            steps={AREA_STEPS}
            unit={t("بالمتر المربع")}
          />
        </Chip>

        <Chip
          id="finishing"
          label={t("التشطيب")}
          summary={finishingLabel}
          active={!!finishingLabel}
        >
          <div className="panelstack">
            {/*
              معجمٌ أوّليٌّ يُعاير ميدانياً (MELK-0016): ثلاثُ حالاتٍ هي ما
              يقوله السوق، وتوسيعُها قرارٌ بعد خمسين إعلاناً لا الآن.
            */}
            <PickList
              name="finishing"
              value={state.finishing}
              anyLabel={t("أي تشطيب")}
              options={FINISHING_KINDS}
            />
            <button type="submit" className="btn btn--sm">{t("تطبيق")}</button>
          </div>
        </Chip>

        {/*
          **المحافظةُ ثم المركز، لا قائمةٌ واحدة.** كانت قائمةً بستةَ عشرَ مركزاً
          من محافظةٍ واحدة؛ والشجرةُ الآن 365 مركزاً في 27 محافظة، ولا تُعرض
          365 خياراً في منسدلةٍ واحدة. والتفصيل في `AreaPicker`.
        */}
        <Chip id="place" label={t("المكان")} summary={placeSummary} active={!!placeSummary}>
          <div className="panelstack">
            <AreaPicker
              idPrefix="filter"
              governorates={governorates}
              markazes={markazes}
              governorate={state.governorate}
              areaId={state.areaId === state.governorate ? undefined : state.areaId}
            />
            <button type="submit" className="btn btn--sm">{t("تطبيق")}</button>
          </div>
        </Chip>

        <Chip id="type" label={t("نوع العقار")} summary={typeLabel} active={!!typeLabel}>
          <div className="panelstack">
            <PickList
              name="type"
              value={state.type}
              anyLabel={t("كل الأنواع")}
              options={PROPERTY_TYPES}
            />
            <button type="submit" className="btn btn--sm">{t("تطبيق")}</button>
          </div>
        </Chip>

        <Chip
          id="sort"
          label={t("الترتيب")}
          summary={sortLabel}
          active={!!state.sort && state.sort !== "newest"}
        >
          <div className="panelstack">
            {/*
              الترتيبُ يختاره الباحث، **ولا يدخله اكتمالٌ ولا دفع** (MELK-0016
              §4 · MELK-0017): كلُّ خيارٍ هنا حقلٌ محايدٌ على الإعلان، ولا
              يُشترى أحدُها.
            */}
            <PickList name="sort" value={state.sort ?? "newest"} options={SORTS} />
            <button type="submit" className="btn btn--sm">{t("تطبيق")}</button>
          </div>
        </Chip>

        <a className="filterbar__reset" href={href("/listings")}>{t("مسح الكل")}</a>
      </div>
    </form>
  );
}

/** قائمةُ اختيارٍ واحد، أزراراً لا `select`: تُقرأ كلُّها بلا فتح. */
function PickList({
  name,
  value,
  options,
  anyLabel,
  scroll,
}: {
  name: string;
  value?: string;
  options: readonly { value: string; label: string }[];
  anyLabel?: string;
  scroll?: boolean;
}) {
  const { t } = useT();
  return (
    <ul className={scroll ? "picks picks--scroll" : "picks"}>
      {anyLabel ? (
        <li>
          <label className={!value ? "picks__opt picks__opt--on" : "picks__opt"}>
            <input
              className="visually-hidden"
              type="radio"
              name={name}
              value=""
              defaultChecked={!value}
            />
            {anyLabel}
          </label>
        </li>
      ) : null}
      {options.map((o) => (
        <li key={o.value}>
          <label className={o.value === value ? "picks__opt picks__opt--on" : "picks__opt"}>
            <input
              className="visually-hidden"
              type="radio"
              name={name}
              value={o.value}
              defaultChecked={o.value === value}
            />
            {t(o.label)}
          </label>
        </li>
      ))}
    </ul>
  );
}

/**
 * «من ٥٠٠٬٠٠٠» · «حتى ٢٬٠٠٠٬٠٠٠» · «من ٥٠٠٬٠٠٠ إلى ٢٬٠٠٠٬٠٠٠».
 *
 * **والحدّان بكلمتين لا بشَرطة، وكلُّ رقمٍ معزولٌ اتجاهياً.** الأرقامُ لاتينية
 * والسياقُ عربيّ، فخوارزميةُ الاتجاه ثنائيِّ الجهة تُعيد ترتيبَ ما بين
 * الرقمين: كُتب «500,000 – 2,000,000» فظهر على الشاشة «2,000,000 – 500,000» —
 * أي أن الباحث يرى حدَّه الأقصى في موضع الأدنى. رأيتُه في لقطةٍ للشريط.
 *
 * و`\u2068` (FSI) و`\u2069` (PDI) يعزلان كلَّ رقمٍ في جزيرةٍ اتجاهية، فيبقى
 * موضعُه من الكلمتين كما كُتب.
 */
function rangeSummary(
  t: T,
  low: string | undefined,
  high: string | undefined,
  show: (n: number) => string,
) {
  const isolate = (text: string) => `\u2068${text}\u2069`;
  const lowNumber = low ? Number(low) : NaN;
  const highNumber = high ? Number(high) : NaN;
  const hasLow = Number.isFinite(lowNumber);
  const hasHigh = Number.isFinite(highNumber);
  if (hasLow && hasHigh) {
    return t("من {low} إلى {high}", { low: isolate(show(lowNumber)), high: isolate(show(highNumber)) });
  }
  if (hasLow) return t("من {low}", { low: isolate(show(lowNumber)) });
  if (hasHigh) return t("حتى {high}", { high: isolate(show(highNumber)) });
  return undefined;
}
