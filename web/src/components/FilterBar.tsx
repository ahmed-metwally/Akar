"use client";

import { useState } from "react";
import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { SearchIcon } from "./icons";

const SORTS = [
  { value: "newest", label: "الأحدث نشراً" },
  { value: "price_asc", label: "الأقلّ سعراً" },
  { value: "price_desc", label: "الأعلى سعراً" },
] as const;

/**
 * **سطحُ التصفية الوحيد في صفحة النتائج.**
 *
 * وكانت المرشِّحاتُ في القائمة الجانبية ومعها شريطُ الواجهة، فظهر السطحان على
 * شاشةٍ واحدة يسألان الأسئلة نفسها — ولا يعرف الزائرُ أيُّهما الذي يعمل، ولا
 * أيُّهما يَصدُق إن اختلفا. فصار واحداً، أفقياً فوق النتائج، والجانبيةُ
 * للتنقّل وحدَه.
 *
 * **وهو نموذجٌ يُرسَل**: كلُّ حقلٍ داخل `form` يقصد `/listings`، فيعمل بلا
 * جافاسكربت. وما تضيفه جافاسكربت إظهارُ الاختيار الحيّ لا غير.
 */
export function FilterBar({
  q,
  purpose,
  markaz,
  type,
  budget,
  sort,
  markazOptions,
}: {
  q?: string;
  purpose: Purpose;
  markaz?: string;
  type?: string;
  budget?: string;
  sort?: string;
  markazOptions: readonly string[];
}) {
  const [want, setWant] = useState<Purpose>(purpose);

  return (
    <form className="filterbar" action="/listings" method="get" role="search">
      <div className="filterbar__row">
        <div className="filterbar__search">
          <span className="filterbar__icon"><SearchIcon /></span>
          <label className="visually-hidden" htmlFor="q">ابحث برقم الإعلان أو باسم المركز</label>
          {/*
            صندوقٌ واحدٌ حرّ: الباحثُ يكتب ما يعرفه لا ما نُصنّفه — رقمَ إعلانٍ
            سمعه في التليفون، أو اسمَ مركز. والرقمُ يُميَّز بشكله.
          */}
          <input
            id="q"
            name="q"
            type="search"
            defaultValue={q ?? ""}
            placeholder="رقم الإعلان أو اسم المركز"
            className="filterbar__input"
          />
        </div>

        <div className="seg seg--inline">
          {(["sale", "rent"] as const).map((option) => (
            <label key={option} className={option === want ? "seg__opt seg__opt--on" : "seg__opt"}>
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

        <button type="submit" className="btn btn--lg filterbar__go">
          <SearchIcon />
          بحث
        </button>
      </div>

      <div className="filterbar__row filterbar__row--fields">
        <div className="field">
          <label className="field__label" htmlFor="f-markaz">المركز</label>
          <select id="f-markaz" name="markaz" className="select" defaultValue={markaz ?? ""}>
            <option value="">كلُّ المراكز</option>
            {markazOptions.map((m) => <option key={m} value={m}>{m}</option>)}
          </select>
        </div>

        <div className="field">
          <label className="field__label" htmlFor="f-type">نوعُ العقار</label>
          <select id="f-type" name="type" className="select" defaultValue={type ?? ""}>
            <option value="">كلُّ الأنواع</option>
            {PROPERTY_TYPES.map((t) => <option key={t.value} value={t.value}>{t.label}</option>)}
          </select>
        </div>

        <div className="field">
          <label className="field__label" htmlFor="f-budget">الميزانية</label>
          <select id="f-budget" name="budget" className="select" defaultValue={budget ?? ""}>
            <option value="">أيُّ سعر</option>
            {BUDGET_BANDS.map((b) => <option key={b.value} value={b.value}>{b.label}</option>)}
          </select>
        </div>

        <div className="field">
          <label className="field__label" htmlFor="f-sort">الترتيب</label>
          {/*
            الترتيبُ يختاره الباحث، ولا يدخله اكتمالٌ ولا دفع (MELK-0016 §4).
            **ولا ترتيبَ بالمساحة**: صفةُ عقارٍ خلف الحدّ، وفرزُها يستلزم قراءةَ
            كلِّ المطابق في كل طلب — موضعُها `discovery` حين يُبنى.
          */}
          <select id="f-sort" name="sort" className="select" defaultValue={sort ?? "newest"}>
            {SORTS.map((s) => <option key={s.value} value={s.value}>{s.label}</option>)}
          </select>
        </div>

        <a className="filterbar__reset" href="/listings">مسحُ الكل</a>
      </div>
    </form>
  );
}
