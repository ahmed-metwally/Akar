import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { HeroVideo } from "./HeroVideo";
import { CashIcon, HomeIcon, PinIcon, SearchIcon } from "./icons";

/**
 * واجهةُ الصفحة.
 *
 * والبانرُ صورةٌ ولّدها مالكُ المنتج بالذكاء الاصطناعي لهذا الغرض (15 ديسمبر
 * 2026) — لا صورةَ منسوخةٌ من الإنترنت، ولا صورةَ عقارٍ تُدّعى أنها لوحدةٍ معروضة.
 *
 * **ونصُّ البانر مطبوعٌ داخل الصورة**، فلا يقرؤه قارئُ الشاشة ولا محرّكُ البحث.
 * ولأن MELK-0029 يبني حجّتَه على الفهرسة، يبقى العنوانُ نصّاً حيّاً مخفيّاً
 * بصريّاً، ويحمل `alt` نفسَ ما في الصورة. وهذا تعويضٌ لا بديل: نصٌّ معروضٌ
 * بالفعل أفضل، ويُعاد النظرُ فيه إن صار البانرُ نصّاً فوق صورة.
 */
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
        <h1 className="visually-hidden">
          مِلْك .. بوّابتك للعقار في مصر — ابحث، قارن، واحصل على أفضل فرصة
          لامتلاك أو إيجار أو بيع عقارك بدون وسيط نهائياً
        </h1>
        <img
          className="hero__banner"
          src="/banner.jpg"
          alt="مِلْك .. بوّابتك للعقار في مصر. ابحث، قارن، واحصل على فرصة لامتلاك عقارك المثالي. توثيقُ الملكية وضمانُ الحقوق · معلوماتٌ موثوقة وقراراتٌ أفضل · تجربةُ بحثٍ سهلةٌ وسريعة."
          width={1920}
          height={720}
        />
        {/* التناوبُ نفسُه بالـ CSS وحده، فالواجهةُ تبقى معروضةً من الخادم.
            ويُخفى الفيديو كاملاً لمن طلب تقليلَ الحركة. */}
        <HeroVideo />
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
