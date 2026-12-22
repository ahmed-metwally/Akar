import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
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
    <section className="relative overflow-hidden bg-navy text-on-dark">
      {/* وهجٌ ذهبيٌّ خافتٌ على طرف البداية — عمقٌ بلا تدرّجٍ صارخ. */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -top-40 -start-40 size-[32rem] rounded-full bg-gold/10 blur-3xl"
      />

      <div className="relative mx-auto max-w-[1180px] px-6 pt-20 pb-14">
        <div>
          {/* بلا سقفِ عرضٍ على العنوان: البانرُ كان يملأ نصفَ الصفّ، وبعد
              حذفه صار حدُّ `20ch` يترك ثلثَ العرض فارغاً. */}
          <h1 className="font-display text-[3.25rem]/[1.2] text-balance">
            كلُّ إعلانٍ هنا{" "}
            {/* الكلمةُ الوحيدةُ بالذهبي في الصفحة: هي دعوى المنصة كلُّها. */}
            <span className="text-gold">من مالكه</span>.
          </h1>

          <p className="mt-6 max-w-[62ch] text-[1.0625rem] text-on-dark/70">
            لا وسيط، ولا رقمٌ مجهول. إثباتُ ملكيةٍ مقبولٌ قبل النشر، وتاريخُ
            السعر مرصودٌ كما جرى — لا كما يُقال.
          </p>

          {/* ثلاثُ دعاوى بخيطٍ ذهبيٍّ رفيع، لا ثلاثُ بطاقاتٍ بظلال.
              الخيطُ يفصل ويُرتّب بثُمن ما يُكلّفه الصندوق. */}
          <ul className="mt-12 grid gap-x-10 gap-y-3 text-small text-on-dark/75 sm:grid-cols-3">
            {[
              "إثباتُ ملكيةٍ قبل النشر",
              "تاريخُ السعر مرصود",
              "التواصلُ داخل المنصة",
            ].map((claim) => (
              <li key={claim} className="border-t-2 border-gold pt-3">
                {claim}
              </li>
            ))}
          </ul>
        </div>

      </div>

      {/* ═══ أداةُ البحث ═══
          على الأرضية الكحلية لا بطاقةً بيضاءَ تطفو فوق صورة. والحقولُ
          مفصولةٌ بخيطٍ منطقيٍّ (`divide-x` يتبع الاتجاه في RTL). */}
      <div className="relative mx-auto max-w-[1180px] px-6 pb-16">
        <form
          action="/listings"
          method="get"
          className="rounded-card border border-on-dark/15 bg-on-dark/5 p-2 backdrop-blur-sm"
        >
          <div className="flex flex-col gap-2 lg:flex-row lg:items-stretch">
            {/* حقلُ النصّ الحرّ أوسعُ من غيره: هو الأكثرُ استعمالاً، ويقبل
                رقمَ إعلانٍ يُقال في التليفون كما يقبل اسمَ مكان. */}
            <label className="flex flex-[1.6] items-center gap-3 rounded-card bg-paper px-4 py-3">
              <SearchIcon />
              <span className="sr-only">ابحث</span>
              <input
                type="search"
                name="q"
                placeholder="رقم الإعلان، أو اسم المركز"
                className="min-h-11 w-full border-0 bg-transparent text-body text-ink outline-none placeholder:text-faint"
              />
            </label>

            <div className="flex flex-[2] gap-2">
              <AreaPicker
                governorates={governorates}
                markazes={markazes}
                governorate={governorate}
                areaId={areaId}
                idPrefix="hero"
              />
            </div>

            <label className="flex flex-1 items-center gap-3 rounded-card bg-paper px-4 py-3">
              <HomeIcon size={19} />
              <span className="sr-only">نوع العقار</span>
              <select
                name="type"
                defaultValue=""
                className="min-h-11 w-full cursor-pointer border-0 bg-transparent text-body text-ink outline-none"
              >
                <option value="">كلُّ الأنواع</option>
                {PROPERTY_TYPES.map((t) => (
                  <option key={t.value} value={t.value}>
                    {t.label}
                  </option>
                ))}
              </select>
            </label>

            <label className="flex flex-1 items-center gap-3 rounded-card bg-paper px-4 py-3">
              <CashIcon />
              <span className="sr-only">الميزانية</span>
              <select
                name="budget"
                defaultValue=""
                className="min-h-11 w-full cursor-pointer border-0 bg-transparent text-body text-ink outline-none"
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
              className="min-h-11 rounded-card bg-gold px-8 text-body font-semibold text-navy-deep transition-colors hover:bg-on-dark focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-on-dark"
            >
              بحث
            </button>
          </div>
        </form>

        <p className="mt-3 text-small text-on-dark/55">
          كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط — فلا وسمَ
          تحقُّقٍ على بطاقةٍ دون أخرى.
        </p>
      </div>
    </section>
  );
}
