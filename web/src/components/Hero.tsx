import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { CashIcon, HomeIcon, PinIcon, SearchIcon } from "./icons";

/**
 * واجهةُ الصفحة.
 *
 * والخلفيةُ **مرسومةٌ هنا** لا صورةٌ منسوخة: لا صورةَ عقارٍ تُدّعى قبل أن تصل
 * صورُ الملّاك، ولا صورةَ من الإنترنت تُوضع مكانها.
 */
function Skyline() {
  return (
    <svg viewBox="0 0 1440 420" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#24395f" />
          <stop offset="100%" stopColor="#16233e" />
        </linearGradient>
        <linearGradient id="glow" x1="1" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#c6a04a" stopOpacity="0.30" />
          <stop offset="60%" stopColor="#c6a04a" stopOpacity="0" />
        </linearGradient>
      </defs>
      <rect width="1440" height="420" fill="url(#sky)" />
      <rect width="1440" height="420" fill="url(#glow)" />
      <g fill="#1d2f52" stroke="#c6a04a" strokeWidth="1.2" strokeOpacity="0.55">
        <path d="M60 420V250h86v170M78 272h20M114 272h20M78 306h20M114 306h20M78 340h20M114 340h20" />
        <path d="M180 420V178l46-32 46 32v242M204 212h36M204 252h36M204 292h36M204 332h36" />
        <path d="M310 420V286h104v134M332 310h24M374 310h24M332 350h24M374 350h24" />
        <path d="M452 420V150h74v270M472 184h34M472 226h34M472 268h34M472 310h34M489 150v-26" />
        <path d="M566 420V230h96v190M588 256h24M630 256h24M588 300h24M630 300h24M588 344h24M630 344h24" />
        <path d="M702 420V300q0-52 52-52t52 52v120" />
        <path d="M846 420V196h66v224M866 228h28M866 268h28M866 308h28M866 348h28" />
        <path d="M952 420V262h86v158M974 288h20M1010 288h20M974 330h20M1010 330h20" />
        <path d="M1078 420V130l32-40 32 40v290M1100 176h34M1100 220h34M1100 264h34M1100 308h34" />
        <path d="M1182 420V296h70v124M1202 322h24" />
        <path d="M1292 420V214h74v206M1312 244h34M1312 288h34M1312 332h34" />
      </g>
      <path d="M0 418h1440" stroke="#c6a04a" strokeOpacity="0.5" strokeWidth="1.4" />
    </svg>
  );
}

export function Hero({
  purpose,
  markazOptions,
}: {
  purpose: Purpose;
  markazOptions: readonly string[];
}) {
  return (
    <>
      <section className="hero">
        <div className="hero__art">
          <Skyline />
        </div>
        <div className="hero__scrim" />
        <div className="hero__inner">
          <h1 className="hero__title">مِلْك .. بوّابتك للعقار في الشرقية</h1>
          <p className="hero__lead">
            ابحث، قارِن، واحصل على أفضل فرصة لامتلاك عقارك المثالي — من صاحبه
            مباشرةً، بإثبات ملكيةٍ مُراجَع.
          </p>
        </div>
      </section>

      <form className="searchbar" action="/listings" method="get">
        <input type="hidden" name="purpose" value={purpose} />
        <div className="searchbar__card">
          <div className="searchbar__field">
            <span className="searchbar__icon"><PinIcon /></span>
            <label className="visually-hidden" htmlFor="hero-markaz">المركز</label>
            <select id="hero-markaz" name="markaz" className="searchbar__select" defaultValue="">
              <option value="">المركز</option>
              {markazOptions.map((m) => (
                <option key={m} value={m}>{m}</option>
              ))}
            </select>
          </div>

          <div className="searchbar__field">
            <span className="searchbar__icon"><HomeIcon size={19} /></span>
            <label className="visually-hidden" htmlFor="hero-type">نوع العقار</label>
            <select id="hero-type" name="type" className="searchbar__select" defaultValue="">
              <option value="">نوع العقار</option>
              {PROPERTY_TYPES.map((t) => (
                <option key={t} value={t}>{t}</option>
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
