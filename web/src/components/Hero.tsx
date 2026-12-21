import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
import { HeroVideo } from "./HeroVideo";
import { CashIcon, HomeIcon, SearchIcon } from "./icons";

export function Hero({
  purpose,
  governorates,
  markazes,
  governorate,
  areaId,
}: {
  purpose: Purpose;
  governorates: readonly AreaNode[];
  markazes: readonly AreaNode[];
  governorate?: string;
  areaId?: string;
}) {
  return (
    <>
      <HeroVideo />

      <form className="searchbar" action="/listings" method="get">
        <input type="hidden" name="purpose" value={purpose} />
        <div className="searchbar__card">
          {/*
            الصندوقُ الحرُّ أولاً، وهو نفسُه صندوقُ `FilterBar` في صفحة النتائج:
            **سؤالٌ واحد في الموضعين**. وكان الباحثُ يأتي برقم إعلانٍ سمعه في
            التليفون فلا يجد أين يلصقه.
          */}
          <div className="searchbar__field searchbar__field--text">
            <span className="searchbar__icon"><SearchIcon /></span>
            <label className="visually-hidden" htmlFor="hero-q">
              ابحث برقم الإعلان أو باسم المكان
            </label>
            <input
              id="hero-q"
              name="q"
              type="search"
              className="searchbar__text"
              placeholder="رقم الإعلان أو اسم المكان"
            />
          </div>

          {/*
            المحافظةُ ثم المركز: الشجرةُ 365 مركزاً في 27 محافظة، وقائمةٌ واحدة
            بـ365 خياراً لا يختار منها أحد. والتفصيل في `AreaPicker`.
          */}
          <AreaPicker
            idPrefix="hero"
            governorates={governorates}
            markazes={markazes}
            governorate={governorate}
            areaId={areaId}
          />

          <div className="searchbar__field">
            <span className="searchbar__icon"><HomeIcon size={19} /></span>
            <label className="visually-hidden" htmlFor="hero-type">نوع العقار</label>
            <select id="hero-type" name="type" className="searchbar__select" defaultValue="">
              <option value="">نوع العقار</option>
              {PROPERTY_TYPES.map((t) => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>

          <div className="searchbar__field">
            <span className="searchbar__icon"><CashIcon /></span>
            <label className="visually-hidden" htmlFor="hero-budget">الميزانية</label>
            <select id="hero-budget" name="budget" className="searchbar__select" defaultValue="">
              <option value="">الميزانية</option>
              {BUDGET_BANDS.map((b) => (
                <option key={b.value} value={b.value}>{b.label}</option>
              ))}
            </select>
          </div>

          <button type="submit" className="btn btn--lg">
            <SearchIcon />
            بحث
          </button>
        </div>
      </form>
    </>
  );
}
