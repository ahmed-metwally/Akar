import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
import { HeroVideo } from "./HeroVideo";
import { CashIcon, HomeIcon, SearchIcon } from "./icons";
import { btnClass } from "./Btn";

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

      <form className="relative z-2 mx-auto -mt-[46px] max-w-[1280px] px-7" action="/listings" method="get">
        <input type="hidden" name="purpose" value={purpose} />
        <div className="flex items-stretch gap-0 rounded-xl bg-surface p-2.5 shadow-raised">
          {/*
            الصندوقُ الحرُّ أولاً، وهو نفسُه صندوقُ `FilterBar` في صفحة النتائج:
            **سؤالٌ واحد في الموضعين**. وكان الباحثُ يأتي برقم إعلانٍ سمعه في
            التليفون فلا يجد أين يلصقه.
          */}
          <div className="flex min-w-0 flex-1 items-center gap-2.5 px-4 py-1.5">
            <span className="shrink-0 text-brand"><SearchIcon /></span>
            <label className="sr-only" htmlFor="hero-q">
              ابحث برقم الإعلان أو باسم المكان
            </label>
            <input
              id="hero-q"
              name="q"
              type="search"
              /* **كان بلا تنسيقٍ البتّة**: `searchbar__text` صنفٌ لا قاعدةَ
                 له في الورقة، فورث الحقلُ افتراضَ المتصفّح — نصٌّ رماديٌّ
                 صغير بجوار قوائمَ كحليّةٍ عريضة، في أبرز موضعٍ في الصفحة.
                 والآن يُساوي جيرانَه. */
              className="min-h-[44px] w-full border-0 bg-transparent text-[15px] font-semibold text-brand placeholder:font-normal placeholder:text-faint focus:rounded focus:outline-2 focus:outline-offset-2 focus:outline-accent"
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

          <div className="flex min-w-0 flex-1 items-center gap-2.5 border-s border-hair px-4 py-1.5">
            <span className="shrink-0 text-brand"><HomeIcon size={19} /></span>
            <label className="sr-only" htmlFor="hero-type">نوع العقار</label>
            <select id="hero-type" name="type" className="min-h-[44px] w-full cursor-pointer border-0 bg-transparent text-[15px] font-semibold text-brand focus:rounded focus:outline-2 focus:outline-offset-2 focus:outline-accent" defaultValue="">
              <option value="">نوع العقار</option>
              {PROPERTY_TYPES.map((t) => (
                <option key={t.value} value={t.value}>{t.label}</option>
              ))}
            </select>
          </div>

          <div className="flex min-w-0 flex-1 items-center gap-2.5 border-s border-hair px-4 py-1.5">
            <span className="shrink-0 text-brand"><CashIcon /></span>
            <label className="sr-only" htmlFor="hero-budget">الميزانية</label>
            <select id="hero-budget" name="budget" className="min-h-[44px] w-full cursor-pointer border-0 bg-transparent text-[15px] font-semibold text-brand focus:rounded focus:outline-2 focus:outline-offset-2 focus:outline-accent" defaultValue="">
              <option value="">الميزانية</option>
              {BUDGET_BANDS.map((b) => (
                <option key={b.value} value={b.value}>{b.label}</option>
              ))}
            </select>
          </div>

          <button type="submit" className={btnClass("accent", "lg")}>
            <SearchIcon />
            بحث
          </button>
        </div>
      </form>
    </>
  );
}
