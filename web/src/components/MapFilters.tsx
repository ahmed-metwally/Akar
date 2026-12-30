import {
  AREA_STEPS,
  COUNT_STEPS,
  FINISHING_KINDS,
  PRICE_STEPS,
  PROPERTY_TYPES,
} from "@/lib/search-filters";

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
export function MapFilters({ state, clearHref }: { state: MapFilterState; clearHref: string }) {
  const count = activeFilters(state);
  return (
    <details className="mapfilters">
      <summary className="mapfilters__toggle">
        الفلاتر{count ? <span className="mapfilters__count">{count}</span> : null}
      </summary>
      <form className="mapfilters__panel" action="/map" method="get">
        {state.area ? <input type="hidden" name="area" value={state.area} /> : null}

        <label className="mapfilters__field">
          <span>الغرض</span>
          <select name="purpose" defaultValue={state.purpose}>
            <option value="sale">للبيع</option>
            <option value="rent">للإيجار</option>
          </select>
        </label>

        <label className="mapfilters__field">
          <span>القسم</span>
          <select name="type" defaultValue={state.type ?? ""}>
            <option value="">كلُّ الأقسام</option>
            {PROPERTY_TYPES.map((t) => (
              <option key={t.value} value={t.value}>{t.plural}</option>
            ))}
          </select>
        </label>

        <fieldset className="mapfilters__pair">
          <legend>السعر (جنيه)</legend>
          <Steps name="min_price" value={state.minPrice} empty="من" steps={PRICE_STEPS} />
          <Steps name="max_price" value={state.maxPrice} empty="إلى" steps={PRICE_STEPS} />
        </fieldset>

        <fieldset className="mapfilters__pair">
          <legend>المساحة</legend>
          <Steps name="min_area" value={state.minArea} empty="من" steps={AREA_STEPS} />
          <Steps name="max_area" value={state.maxArea} empty="إلى" steps={AREA_STEPS} />
        </fieldset>

        <fieldset className="mapfilters__pair">
          <legend>الغرف والحمّامات</legend>
          <Steps name="rooms" value={state.rooms} empty="الغرف" steps={counts("غرف")} />
          <Steps name="baths" value={state.baths} empty="الحمّامات" steps={counts("حمّام")} />
        </fieldset>

        <label className="mapfilters__field">
          <span>التشطيب</span>
          <select name="finishing" defaultValue={state.finishing ?? ""}>
            <option value="">أيُّ تشطيب</option>
            {FINISHING_KINDS.map((f) => (
              <option key={f.value} value={f.value}>{f.label}</option>
            ))}
          </select>
        </label>

        <div className="mapfilters__actions">
          <button type="submit" className="mapfilters__apply">عرضُ النتائج</button>
          <a className="mapfilters__clear" href={clearHref}>مسحُ الفلاتر</a>
        </div>
      </form>
    </details>
  );
}

function Steps({
  name,
  value,
  empty,
  steps,
}: {
  name: string;
  value?: string;
  empty: string;
  steps: readonly { value: string; label: string }[];
}) {
  return (
    <select name={name} defaultValue={value ?? ""} aria-label={empty}>
      <option value="">{empty}</option>
      {steps.map((s) => (
        <option key={s.value} value={s.value}>{s.label}</option>
      ))}
    </select>
  );
}

const counts = (unit: string) => COUNT_STEPS.map((n) => ({ value: String(n), label: `${n}+ ${unit}` }));
