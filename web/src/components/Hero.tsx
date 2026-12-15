import type { Purpose } from "@/lib/display";
import { PinIcon, SearchIcon, TagIcon } from "./icons";

/** أفقٌ خطّيٌّ مرسومٌ هنا — لا صورةَ حقيقيةٍ تُدّعى حتى تأتي صورُ العقارات. */
function Skyline() {
  return (
    <svg viewBox="0 0 1200 320" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
      <g fill="none" stroke="#c6a04a" strokeWidth="1.6" opacity="0.85">
        <path d="M0 300h1200" />
        <path d="M40 300V200h70v100M60 215h30M60 240h30M60 265h30" />
        <path d="M140 300V150l40-28 40 28v150M160 180h40M160 215h40M160 250h40" />
        <path d="M250 300V230h90v70M268 248h18M308 248h18" />
        <path d="M370 300V120h60v180M386 150h28M386 190h28M386 230h28M400 120V96" />
        <path d="M470 300V190h80v110M488 212h20M512 212h20M488 248h20M512 248h20" />
        <path d="M580 300V240q0-40 40-40t40 40v60" />
        <path d="M690 300V160h54v140M704 188h26M704 222h26M704 256h26" />
        <path d="M780 300V210h70v90M798 232h16M826 232h16" />
        <path d="M880 300V100l26-34 26 34v200M898 140h28M898 180h28M898 220h28" />
        <path d="M965 300V236h58v64" />
        <path d="M1050 300V168h60v132M1066 196h28M1066 232h28M1066 268h28" />
        <path d="M1140 300V228h40v72" />
      </g>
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
            ابحث بين إعلاناتِ ملّاكٍ مرّ كلٌّ منها ببوّابة إثبات ملكيةٍ يراجعها
            إنسان — بلا سمسارٍ وبلا عمولة.
          </p>
        </div>
      </section>

      <form className="searchbar" action="/listings" method="get">
        <div className="searchbar__card">
          <div className="searchbar__field">
            <span className="searchbar__icon">
              <TagIcon />
            </span>
            <label className="visually-hidden" htmlFor="hero-purpose">
              الغرض
            </label>
            <select
              id="hero-purpose"
              name="purpose"
              className="searchbar__select"
              defaultValue={purpose}
            >
              <option value="sale">للبيع</option>
              <option value="rent">للإيجار</option>
            </select>
          </div>

          <div className="searchbar__field">
            <span className="searchbar__icon">
              <PinIcon />
            </span>
            <label className="visually-hidden" htmlFor="hero-markaz">
              المركز
            </label>
            <select id="hero-markaz" name="markaz" className="searchbar__select" defaultValue="">
              <option value="">كل مراكز الشرقية</option>
              {markazOptions.map((markaz) => (
                <option key={markaz} value={markaz}>
                  {markaz}
                </option>
              ))}
            </select>
          </div>

          <button type="submit" className="btn btn--lg">
            <SearchIcon />
            ابحث
          </button>
        </div>
      </form>

      <p className="searchbar__note">
        التصفيةُ بالغرض والمركز. نوعُ العقار ونطاقُ السعر يُفتحان حين يتجاوز عددُ
        النتائج ما يستعرضه الباحث في جلسةٍ واحدة.
      </p>
    </>
  );
}
