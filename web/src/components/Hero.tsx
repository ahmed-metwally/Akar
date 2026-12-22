import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
import { CashIcon, HomeIcon, SearchIcon } from "./icons";
import { btnClass } from "./Btn";
import { HeroVideo } from "./HeroVideo";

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
    <section className="relative overflow-hidden bg-navy text-on-dark">
      {/* **البانرُ يتصدّر القسم** (قرارُ مالك المنتج، 22 ديسمبر 2026): هو
          مسرحُ الواجهة، يليه الفيديو ثم يعود — والتفصيل في `HeroVideo`.

          **والوهجُ الذهبيُّ سقط**: الكحليُّ مطلوبٌ موحّداً، وبقعةُ الضوء كانت
          تجعل سطحَ الهيرو أفتحَ في جانبٍ منه. */}
      <HeroVideo />

      <div className="relative mx-auto max-w-[1180px] px-6 pt-12 pb-10 text-center">
        <div>
          {/* **موسَّطٌ كبقية الصفحة.** كان محاذياً للبداية، فكان الكتلةَ
              الوحيدةَ المحاذيةَ في صفحةٍ كلُّ عناوينها موسَّطة — وبعد حذف
              البانر بقي نصفُ عرضه أرضيةً كحليةً فارغة. والتوسيطُ يُغلق
              الفراغَ ويُوحّد التأليف. */}
          <h1 className="mx-auto max-w-[30ch] font-display text-[clamp(1.6rem,3vw,2.25rem)]/[1.3] text-balance">
            كلُّ إعلانٍ هنا{" "}
            {/* الكلمةُ الوحيدةُ بالذهبي في الصفحة: هي دعوى المنصة كلُّها. */}
            <span className="text-gold">من مالكه</span>.
          </h1>

          <p className="mx-auto mt-4 max-w-[58ch] text-pretty text-[1.0625rem] text-on-dark">
            لا وسيط، ولا رقمٌ مجهول. إثباتُ ملكيةٍ مقبولٌ قبل النشر، وتاريخُ
            السعر مرصودٌ كما جرى — لا كما يُقال.
          </p>

          {/* ثلاثُ دعاوى بخيطٍ ذهبيٍّ رفيع، لا ثلاثُ بطاقاتٍ بظلال.
              الخيطُ يفصل ويُرتّب بثُمن ما يُكلّفه الصندوق. */}
          <ul className="mx-auto mt-9 grid max-w-[900px] gap-x-8 gap-y-3 text-small text-on-dark sm:grid-cols-3">
            {[
              "إثباتُ ملكيةٍ قبل النشر",
              "تاريخُ السعر مرصود",
              "التواصلُ داخل المنصة",
            ].map((claim) => (
              <li key={claim} className="border-t-2 border-gold pt-3 text-center">
                {claim}
              </li>
            ))}
          </ul>
        </div>

      </div>

      {/* ═══ أداةُ البحث ═══
          على الأرضية الكحلية لا بطاقةً بيضاءَ تطفو فوق صورة. والحقولُ
          مفصولةٌ بخيطٍ منطقيٍّ (`divide-x` يتبع الاتجاه في RTL). */}
      <div className="relative mx-auto max-w-[1180px] px-6 pb-14">
        <form
          action="/listings"
          method="get"
          className="rounded-card border border-on-dark/15 bg-on-dark/5 p-2 backdrop-blur-sm"
        >
          <div className="flex flex-col gap-2 lg:flex-row lg:items-stretch">
            {/* حقلُ النصّ الحرّ أوسعُ من غيره: هو الأكثرُ استعمالاً، ويقبل
                رقمَ إعلانٍ يُقال في التليفون كما يقبل اسمَ مكان. */}
            <label className="flex min-h-12 flex-[1.5] min-w-0 items-center gap-2 rounded-card border border-edge bg-paper px-3 text-faint">
              <SearchIcon size={18} />
              <span className="sr-only">ابحث</span>
              <input
                type="search"
                name="q"
                placeholder="رقم الإعلان، أو اسم المركز"
                className="w-full border-0 bg-transparent py-2 text-body text-ink outline-none placeholder:text-faint"
              />
            </label>

            <div className="flex flex-[2.6] min-w-0 gap-2">
              <AreaPicker
                governorates={governorates}
                markazes={markazes}
                governorate={governorate}
                areaId={areaId}
                idPrefix="hero"
              />
            </div>

            <label className="flex min-h-12 flex-1 min-w-0 items-center gap-2 rounded-card border border-edge bg-paper px-3 text-faint">
              <HomeIcon size={18} />
              <span className="sr-only">نوع العقار</span>
              <select
                name="type"
                defaultValue=""
                className="w-full cursor-pointer border-0 bg-transparent py-2 text-body text-ink outline-none"
              >
                <option value="">كلُّ الأنواع</option>
                {PROPERTY_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex min-h-12 flex-1 min-w-0 items-center gap-2 rounded-card border border-edge bg-paper px-3 text-faint">
              <CashIcon size={18} />
              <span className="sr-only">الميزانية</span>
              <select
                name="budget"
                defaultValue=""
                className="w-full cursor-pointer border-0 bg-transparent py-2 text-body text-ink outline-none"
              >
                <option value="">أيُّ ميزانية</option>
                {BUDGET_BANDS.map((b) => (
                  <option key={b.value} value={b.value}>
                    {b.label}
                  </option>
                ))}
              </select>
            </label>

            <input type="hidden" name="purpose" value={purpose} />
            <button
              type="submit"
              className="min-h-12 rounded-card bg-gold px-10 text-body font-semibold text-navy-deep transition-colors hover:bg-on-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-on-dark"
            >
              بحث
            </button>
          </div>
        </form>

        <p className="mt-3 text-center text-small text-on-dark">
          كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط — فلا وسمَ
          تحقُّقٍ على بطاقةٍ دون أخرى.
        </p>
      </div>
    </section>
  );
}
