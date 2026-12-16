"use client";

import { useEffect, useMemo, useState } from "react";
import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { BookmarkIcon, ChatIcon, ChevronIcon, GridIcon, UserIcon } from "./icons";

const NAV = [
  { href: "/listings", label: "تصفُّح الإعلانات", Icon: GridIcon, ready: true },
  { href: "/saved", label: "بحثي المحفوظ", Icon: BookmarkIcon, ready: true },
  { href: "/messages", label: "رسائلي", Icon: ChatIcon, ready: false },
  { href: "/account", label: "حسابي", Icon: UserIcon, ready: true },
] as const;

/** مطابقةُ اسمٍ عربيّ كما يكتبه الناس: بلا تشكيل، وبهمزاتٍ متساهلة. */
function fold(value: string) {
  return value
    .replace(/[ـً-ْ]/g, "")
    .replace(/[أإآٱ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .trim();
}

/**
 * القائمةُ الجانبية: تنقُّلٌ ثم مرشِّحاتُ بحث.
 *
 * **وهي نموذجٌ يُرسَل، لا واجهةٌ تتظاهر**: كلُّ مرشِّحٍ حقلٌ داخل `form` يقصد
 * `/listings`، فيعمل بالضغط على «تطبيق» حتى بلا جافاسكربت. وما تضيفه
 * جافاسكربت زينةٌ تُسهّل: الطيُّ المحفوظ، وتصفيةُ قائمة المراكز بالكتابة،
 * وعدّادُ المرشِّحات. فإن غابت بقي الجوهرُ عاملاً.
 *
 * ولا يُعرض عددُ النتائج بجوار أيِّ مرشِّح: لا بياناتٍ بعد، ورقمٌ مخترَعٌ هنا
 * أسوأ من لا رقم.
 */
export function Sidebar({
  current,
  purpose,
  markazOptions,
  markaz: markazFromUrl = "",
  kind: kindFromUrl = "",
  budget: budgetFromUrl = "",
}: {
  current: string;
  purpose: Purpose;
  markazOptions: readonly string[];
  /**
   * المرشِّحاتُ القائمة تُبذَر من عنوان الصفحة.
   *
   * **وبغير البذر يُسقط تطبيقُ مرشِّحٍ واحدٍ بقيةَ المرشِّحات**: الراديو غيرُ
   * المؤشَّر لا يُرسَل أصلاً، فكان تغييرُ الميزانية وحدها يمحو المركزَ والنوعَ
   * وتتّسع النتائجُ بلا أن يطلب الباحثُ ذلك — وهو يرى مرشِّحاته «مطبَّقة» في
   * العنوان.
   */
  markaz?: string;
  kind?: string;
  budget?: string;
}) {
  const [railed, setRailed] = useState(false);
  const [scripted, setScripted] = useState(false);
  const [query, setQuery] = useState("");
  const [want, setWant] = useState<Purpose>(purpose);
  const [markaz, setMarkaz] = useState(markazFromUrl);
  const [kind, setKind] = useState(kindFromUrl);
  const [budget, setBudget] = useState(budgetFromUrl);

  useEffect(() => {
    setScripted(true);
    try {
      setRailed(window.localStorage.getItem("melk.sidebar.railed") === "1");
    } catch {
      /* المتصفّحُ قد يمنع التخزين — الطيُّ تفصيلٌ لا يستحقّ تعطُّلَ القائمة */
    }
  }, []);

  function toggleRail() {
    setRailed((on) => {
      const next = !on;
      try {
        window.localStorage.setItem("melk.sidebar.railed", next ? "1" : "0");
      } catch {
        /* كما سبق */
      }
      return next;
    });
  }

  const shown = useMemo(() => {
    const q = fold(query);
    return q ? markazOptions.filter((m) => fold(m).includes(q)) : markazOptions;
  }, [markazOptions, query]);

  const chosen = [markaz, kind, budget].filter(Boolean).length;

  function clearAll() {
    setMarkaz("");
    setKind("");
    setBudget("");
    setQuery("");
  }

  return (
    <aside className={railed ? "sidebar sidebar--rail" : "sidebar"}>
      <div className="sidebar__head">
        <p className="sidebar__brand">البحث</p>
        <button
          type="button"
          className="sidebar__toggle"
          onClick={toggleRail}
          aria-expanded={!railed}
          aria-label={railed ? "توسيع القائمة الجانبية" : "طيّ القائمة الجانبية"}
          title={railed ? "توسيع القائمة" : "طيّ القائمة"}
        >
          <ChevronIcon flipped={railed} />
        </button>
      </div>

      <nav className="sidebar__group" aria-label="تنقّل الباحث">
        <p className="sidebar__label">الباحث</p>
        {NAV.map(({ href, label, Icon, ready }) =>
          ready ? (
            <a
              key={href}
              href={href}
              className={
                href === current ? "sidebar__item sidebar__item--current" : "sidebar__item"
              }
              aria-current={href === current ? "page" : undefined}
              title={label}
            >
              <Icon />
              <span className="sidebar__text">{label}</span>
            </a>
          ) : (
            <span
              key={href}
              className="sidebar__item sidebar__item--pending"
              aria-disabled="true"
              title={`${label} — قريباً`}
            >
              <Icon />
              <span className="sidebar__text">{label}</span>
              <em className="sidebar__soon">قريباً</em>
            </span>
          ),
        )}
      </nav>

      <form className="sidebar__filters" action="/listings" method="get">
        <div className="sidebar__group">
          <p className="sidebar__label">الغرض</p>
          <div className="seg">
            {(["sale", "rent"] as const).map((option) => (
              <label
                key={option}
                className={option === want ? "seg__opt seg__opt--on" : "seg__opt"}
              >
                <input
                  className="visually-hidden"
                  type="radio"
                  name="purpose"
                  value={option}
                  checked={option === want}
                  onChange={() => setWant(option)}
                />
                {purposeLabel(option)}
              </label>
            ))}
          </div>
        </div>

        <div className="sidebar__group">
          <div className="sidebar__labelrow">
            <p className="sidebar__label">المركز</p>
            {markaz ? (
              <button type="button" className="sidebar__clear" onClick={() => setMarkaz("")}>
                مسح
              </button>
            ) : null}
          </div>
          {scripted ? (
            <input
              className="sidebar__search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="اكتب اسمَ مركز"
              aria-label="تصفيةُ قائمة المراكز"
            />
          ) : null}
          <div className="chips chips--tall">
            {shown.map((option) => (
              <label key={option} className={option === markaz ? "chip chip--on" : "chip"}>
                <input
                  className="visually-hidden"
                  type="radio"
                  name="markaz"
                  value={option}
                  checked={option === markaz}
                  onChange={() => setMarkaz(option)}
                />
                {option}
              </label>
            ))}
            {shown.length === 0 ? <p className="sidebar__empty">لا مركزَ بهذا الاسم</p> : null}
          </div>
        </div>

        <div className="sidebar__group">
          <p className="sidebar__label">نوعُ العقار</p>
          <div className="chips">
            {PROPERTY_TYPES.map((option) => (
              <label
                key={option.value}
                className={option.value === kind ? "chip chip--on" : "chip"}
              >
                <input
                  className="visually-hidden"
                  type="radio"
                  name="type"
                  value={option.value}
                  checked={option.value === kind}
                  onChange={() => setKind(option.value)}
                />
                {option.label}
              </label>
            ))}
          </div>
        </div>

        <div className="sidebar__group">
          <p className="sidebar__label">الميزانية</p>
          <div className="chips">
            {BUDGET_BANDS.map((band) => (
              <label key={band.value} className={band.value === budget ? "chip chip--on" : "chip"}>
                <input
                  className="visually-hidden"
                  type="radio"
                  name="budget"
                  value={band.value}
                  checked={band.value === budget}
                  onChange={() => setBudget(band.value)}
                />
                {band.label}
              </label>
            ))}
          </div>
        </div>

        <div className="sidebar__actions">
          <button type="submit" className="btn btn--sm">
            تطبيق{chosen > 0 ? ` (${chosen})` : ""}
          </button>
          <button type="reset" className="btn btn--outline btn--sm" onClick={clearAll}>
            مسحُ الكل
          </button>
        </div>
      </form>

      <div className="sidebar__group">
        <p className="sidebar__note">
          الاكتمالُ يُعرض ولا يُرتِّب: الخاصيةُ الغائبة تُكتب «غير متوفر»، ولا
          يتغيّر بها ترتيبُ النتائج.
        </p>
      </div>
    </aside>
  );
}
