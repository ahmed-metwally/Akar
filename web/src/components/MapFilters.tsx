import {
  AREA_STEPS,
  COUNT_STEPS,
  FINISHING_KINDS,
  PRICE_STEPS,
  PROPERTY_TYPES,
} from "@/lib/search-filters";
import { getT } from "@/lib/i18n/server";
import { localHref } from "@/lib/i18n/locale";
import type { T } from "@/lib/i18n/translate";

/** ما تحمله القائمةُ من الرابط. كلُّه نصٌّ كما يصل، ومُتحقَّقٌ منه في الصفحة. */
export type MapFilterState = {
  purpose: "sale" | "rent";
  type?: string;
  area?: string;
  minPrice?: string;
  maxPrice?: string;
  minArea?: string;
  maxArea?: string;
  rooms?: string;
  baths?: string;
  finishing?: string;
};

/** عددُ ما ضُبط من غير الغرض والمكان — يُكتب على الزرّ. */
export function activeFilters(s: MapFilterState) {
  return [s.type, s.minPrice, s.maxPrice, s.minArea, s.maxArea, s.rooms, s.baths, s.finishing]
    .filter(Boolean).length;
}

/**
 * قائمةُ الفلاتر المنسدلة فوق الخريطة (تذكرة 284).
 *
 * **و`<details>` ونموذجُ GET لا مكوّنُ متصفّح**: تُفتح وتُرسَل بلا سطرِ JavaScript،
 * والنتيجةُ رابطٌ يُحفظ ويُرسَل كباقي حالة الخريطة. والمكانُ المختارُ يُحمل
 * حقلاً مخفيّاً، فالفلترُ لا يُرجع الباحثَ إلى مصر كلِّها.
 */
export async function MapFilters({ state, clearHref }: { state: MapFilterState; clearHref: string }) {
  const { t, locale } = await getT();
  const count = activeFilters(state);
  return (
    <details className="mapfilters">
      <summary className="mapfilters__toggle">
        {t("الفلاتر")}{count ? <span className="mapfilters__count">{count}</span> : null}
      </summary>
      <form className="mapfilters__panel" action={localHref(locale, "/map")} method="get">
        {state.area ? <input type="hidden" name="area" value={state.area} /> : null}

        <label className="mapfilters__field">
          <span>{t("الغرض")}</span>
          <select name="purpose" defaultValue={state.purpose}>
            <option value="sale">{t("للبيع")}</option>
            <option value="rent">{t("للإيجار")}</option>
          </select>
        </label>

        <label className="mapfilters__field">
          <span>{t("القسم")}</span>
          <select name="type" defaultValue={state.type ?? ""}>
            <option value="">{t("كل الأقسام")}</option>
            {PROPERTY_TYPES.map((p) => (
              <option key={p.value} value={p.value}>{t(p.plural)}</option>
            ))}
          </select>
        </label>

        <fieldset className="mapfilters__pair">
          <legend>{t("السعر (جنيه)")}</legend>
          <Steps t={t} name="min_price" value={state.minPrice} empty={t("من")} steps={PRICE_STEPS} />
          <Steps t={t} name="max_price" value={state.maxPrice} empty={t("إلى")} steps={PRICE_STEPS} />
        </fieldset>

        <fieldset className="mapfilters__pair">
          <legend>{t("المساحة")}</legend>
          <Steps t={t} name="min_area" value={state.minArea} empty={t("من")} steps={AREA_STEPS} />
          <Steps t={t} name="max_area" value={state.maxArea} empty={t("إلى")} steps={AREA_STEPS} />
        </fieldset>

        <fieldset className="mapfilters__pair">
          <legend>{t("الغرف والحمامات")}</legend>
          <Steps t={t} name="rooms" value={state.rooms} empty={t("الغرف")} steps={counts(t("{n}+ غرف"))} />
          <Steps t={t} name="baths" value={state.baths} empty={t("الحمامات")} steps={counts(t("{n}+ حمام"))} />
        </fieldset>

        <label className="mapfilters__field">
          <span>{t("التشطيب")}</span>
          <select name="finishing" defaultValue={state.finishing ?? ""}>
            <option value="">{t("أي تشطيب")}</option>
            {FINISHING_KINDS.map((f) => (
              <option key={f.value} value={f.value}>{t(f.label)}</option>
            ))}
          </select>
        </label>

        <div className="mapfilters__actions">
          <button type="submit" className="mapfilters__apply">{t("عرض النتائج")}</button>
          <a className="mapfilters__clear" href={clearHref}>{t("مسح الفلاتر")}</a>
        </div>
      </form>
    </details>
  );
}

function Steps({
  t,
  name,
  value,
  empty,
  steps,
}: {
  t: T;
  name: string;
  value?: string;
  empty: string;
  steps: readonly { value: string; label: string }[];
}) {
  return (
    <select name={name} defaultValue={value ?? ""} aria-label={empty}>
      <option value="">{empty}</option>
      {steps.map((s) => (
        <option key={s.value} value={s.value}>{t(s.label)}</option>
      ))}
    </select>
  );
}

/** `pattern` مُترجَمٌ وفيه `{n}` — «3+ غرف» أو "3+ rooms". */
const counts = (pattern: string) =>
  COUNT_STEPS.map((n) => ({ value: String(n), label: pattern.replace("{n}", String(n)) }));
