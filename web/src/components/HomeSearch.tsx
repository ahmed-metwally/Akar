"use client";

import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import type { Purpose } from "@/lib/display";
import { normalizeArabic } from "@/lib/arabic";
import { useT } from "@/lib/i18n/client";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { SearchIcon } from "./icons";

/** الأسماءُ الإنجليزيةُ في `/en` تُطابَق بلا حالةِ حروف: «giza» هي «Giza». */
const normalize = (s: string) => normalizeArabic(s).toLowerCase();

/** مكانٌ يُقترح في حقل البحث: محافظةٌ أو مركز، ومعرّفُه هو ما يُرسَل. */
export type SearchPlace = { id: string; name: string; parent?: string };

const TABS: readonly { value: Purpose; label: string }[] = [
  { value: "sale", label: "للبيع" },
  { value: "rent", label: "للإيجار" },
];

const ROOMS = ["1", "2", "3", "4", "5"] as const;
const BATHS = ["1", "2", "3", "4"] as const;

/**
 * بطاقةُ البحث في الرئيسية (تذكرة 294): تبويبا «للبيع / للإيجار»، وحقلٌ واحدٌ
 * للمكان أو رقم الإعلان، ثم النوعُ والغرفُ والسعرُ وزرُّ البحث في صفٍّ واحد.
 *
 * **والمكانُ يُرسَل معرّفاً لا اسماً** (MELK-0038): أسماءُ المراكز تتكرّر بين
 * المحافظات، والبحثُ الحرُّ لا يعرف أسماءَ المحافظات. فما يختاره الباحثُ من
 * الاقتراحات، أو يكتبه مطابقاً لاسمٍ، يذهب `area_id`؛ وما عداه يذهب نصّاً حرّاً
 * `q` يطابق رقمَ الإعلان واسمَ المركز. **وبلا جافاسكربت يعمل النموذجُ نفسُه**
 * ويُرسل النصَّ `q`.
 */
export function HomeSearch({
  purpose,
  places,
}: {
  purpose: Purpose;
  places: readonly SearchPlace[];
}) {
  const { t, href } = useT();
  const [tab, setTab] = useState<Purpose>(purpose);
  const [text, setText] = useState("");
  const [area, setArea] = useState<SearchPlace | null>(null);
  const [suggest, setSuggest] = useState(false);
  const [rooms, setRooms] = useState("");
  const [baths, setBaths] = useState("");
  const [bedsOpen, setBedsOpen] = useState(false);
  const bedsRef = useRef<HTMLDivElement>(null);

  const query = normalize(text);
  const hits = useMemo(
    () =>
      query && !area
        ? places.filter((p) => normalize(p.name).includes(query)).slice(0, 8)
        : [],
    [places, query, area],
  );

  // نافذةُ الغرف تُغلق بنقرةٍ خارجها، كما تُغلق أيُّ قائمةٍ منسدلة.
  useEffect(() => {
    if (!bedsOpen) return;
    const close = (event: MouseEvent) => {
      if (!bedsRef.current?.contains(event.target as Node)) setBedsOpen(false);
    };
    document.addEventListener("mousedown", close);
    return () => document.removeEventListener("mousedown", close);
  }, [bedsOpen]);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    // اسمٌ مكتوبٌ يطابق مكاناً بعينه يُعامَل كأنه اختير من القائمة — **وكذا
    // اقتراحٌ وحيد** (تذكرة 296): من كتب «ابوكبير» وضغط «بحث» يريد المكانَ الذي
    // لم تقترح القائمةُ غيرَه، لا نصّاً حرّاً.
    const matches = query
      ? places.filter((p) => normalize(p.name).includes(query))
      : [];
    const exact =
      area ??
      places.find((p) => normalize(p.name) === query) ??
      (matches.length === 1 ? matches[0] : undefined);
    if (exact) {
      data.delete("q");
      data.set("area_id", exact.id);
    }
    // **الحقولُ الفارغةُ لا تدخل الرابط**: `?type=&budget=` ليس بحثاً، ويُقرأ كأنه بحث.
    const params = new URLSearchParams();
    for (const [key, value] of data) {
      if (typeof value === "string" && value.trim()) params.set(key, value.trim());
    }
    window.location.assign(`${href("/listings")}?${params}`);
  }

  const bedsLabel =
    rooms || baths
      ? [rooms && t("{n}+ غرف", { n: rooms }), baths && t("{n}+ حمام", { n: baths })]
          .filter(Boolean)
          .join(" · ")
      : t("الغرف والحمامات");

  return (
    <form
      action={href("/listings")}
      method="get"
      role="search"
      onSubmit={submit}
      className="homesearch rounded-[18px] bg-paper px-5 pb-8 pt-3 shadow-[0_24px_60px_-28px_rgb(17_24_39/0.45)] sm:px-8"
    >
      <div className="grid grid-cols-2" role="group" aria-label={t("الغرض")}>
        {TABS.map((tb) => (
          <button
            key={tb.value}
            type="button"
            aria-pressed={tab === tb.value}
            onClick={() => setTab(tb.value)}
            className={`border-b-[3px] py-4 text-[1.05rem] transition-colors ${
              tab === tb.value
                ? "border-brand font-bold text-title"
                : "border-hair font-medium text-muted hover:text-title"
            }`}
          >
            {t(tb.label)}
          </button>
        ))}
      </div>
      <input type="hidden" name="purpose" value={tab} />

      <div className="relative mt-6">
        <label className="flex h-14 items-center gap-3 rounded-[12px] border border-edge bg-paper px-4 text-faint focus-within:border-brand">
          <SearchIcon size={22} />
          <span className="sr-only">{t("المكان أو رقم الإعلان")}</span>
          <input
            type="search"
            name="q"
            value={text}
            autoComplete="off"
            onChange={(event) => {
              setText(event.target.value);
              setArea(null);
              setSuggest(true);
            }}
            onFocus={() => setSuggest(true)}
            onBlur={() => setSuggest(false)}
            placeholder={t("المحافظة، أو المركز، أو رقم الإعلان")}
            className="h-full w-full border-0 bg-transparent text-[1.05rem] text-ink outline-none placeholder:text-faint"
          />
        </label>
        {suggest && hits.length ? (
          <ul className="absolute inset-x-0 top-full z-30 mt-1.5 max-h-72 overflow-auto rounded-[12px] border border-hair bg-paper py-1.5 shadow-[0_16px_36px_-18px_rgb(17_24_39/0.4)]">
            {hits.map((p) => (
              <li key={p.id}>
                <button
                  type="button"
                  // `mousedown` لا `click`: الحقلُ يفقد التركيزَ قبل النقرة فتُغلق القائمة.
                  onMouseDown={(event) => {
                    event.preventDefault();
                    setArea(p);
                    setText(p.name);
                    setSuggest(false);
                  }}
                  className="flex w-full items-baseline gap-2 px-4 py-2.5 text-start hover:bg-brand-wash"
                >
                  <b className="font-semibold text-title">{p.name}</b>
                  {p.parent ? <small className="text-faint">{p.parent}</small> : null}
                </button>
              </li>
            ))}
          </ul>
        ) : null}
      </div>

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-[1fr_1fr_1fr_minmax(11rem,auto)]">
        <label className="homesearch__field">
          <span className="sr-only">{t("نوع العقار")}</span>
          <select name="type" defaultValue="">
            <option value="">{t("نوع العقار")}</option>
            {PROPERTY_TYPES.map((pt) => (
              <option key={pt.value} value={pt.value}>
                {t(pt.label)}
              </option>
            ))}
          </select>
          <Chevron />
        </label>

        <div className="relative" ref={bedsRef}>
          <button
            type="button"
            aria-expanded={bedsOpen}
            onClick={() => setBedsOpen((open) => !open)}
            className={`homesearch__field w-full ${rooms || baths ? "text-ink" : "text-muted"}`}
          >
            <span className="truncate">{bedsLabel}</span>
            <Chevron />
          </button>
          {rooms ? <input type="hidden" name="min_rooms" value={rooms} /> : null}
          {baths ? <input type="hidden" name="min_bathrooms" value={baths} /> : null}
          {bedsOpen ? (
            <div className="absolute inset-x-0 top-full z-30 mt-1.5 min-w-[17rem] rounded-[12px] border border-hair bg-paper p-4 shadow-[0_16px_36px_-18px_rgb(17_24_39/0.4)]">
              <Choice label={t("غرف النوم")} options={ROOMS} value={rooms} onChange={setRooms} />
              <Choice label={t("الحمامات")} options={BATHS} value={baths} onChange={setBaths} />
            </div>
          ) : null}
        </div>

        <label className="homesearch__field">
          <span className="sr-only">{t("نطاق السعر")}</span>
          <select name="budget" defaultValue="">
            <option value="">{t("نطاق السعر")}</option>
            {BUDGET_BANDS.map((b) => (
              <option key={b.value} value={b.value}>
                {t(b.label)}
              </option>
            ))}
          </select>
          <Chevron />
        </label>

        <button
          type="submit"
          className="inline-flex h-14 items-center justify-center gap-2 rounded-[12px] bg-brand px-10 text-[1.1rem] font-semibold text-on-dark transition-colors hover:bg-brand-lift focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
        >
          {t("بحث")}
        </button>
      </div>
    </form>
  );
}

/** صفُّ أزرارٍ «١+ ٢+ ٣+» — ونقرةٌ ثانيةٌ على المختار تُلغيه. */
function Choice({
  label,
  options,
  value,
  onChange,
}: {
  label: string;
  options: readonly string[];
  value: string;
  onChange: (next: string) => void;
}) {
  return (
    <fieldset className="mb-3 last:mb-0">
      <legend className="mb-2 text-small font-semibold text-title">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((o) => (
          <button
            key={o}
            type="button"
            aria-pressed={value === o}
            onClick={() => onChange(value === o ? "" : o)}
            className={`min-w-11 rounded-full border px-3 py-1.5 text-small font-semibold ${
              value === o
                ? "border-brand bg-brand text-on-dark"
                : "border-edge text-ink hover:border-brand"
            }`}
          >
            {o}+
          </button>
        ))}
      </div>
    </fieldset>
  );
}

function Chevron() {
  return (
    <svg
      aria-hidden="true"
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      className="pointer-events-none shrink-0 text-muted"
    >
      <path d="m6 9 6 6 6-6" />
    </svg>
  );
}
