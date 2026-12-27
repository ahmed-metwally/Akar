import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
import { CashIcon, HomeIcon, ScaleIcon, SealIcon, SearchIcon, ShieldIcon } from "./icons";
import { btnClass } from "./Btn";
import { HeroStage } from "./HeroStage";

/** البراهينُ الثلاثةُ التي كانت مطبوعةً في البانر — صارت نصّاً حيّاً. */
const CLAIMS = [
  { icon: <ShieldIcon size={28} />, text: "توثيقُ الملكية\nوضمانُ الحقوق" },
  { icon: <ScaleIcon size={28} />,  text: "معلوماتٌ موثوقة\nوقراراتٌ أفضل" },
  { icon: <SearchIcon size={28} />, text: "تجربةُ بحثٍ\nسهلةٌ وسريعة" },
] as const;

export function Hero({
  purpose,
  governorates,
  markazes,
  markazesByGov,
  governorate,
  areaId,
}: {
  purpose: Purpose;
  governorates: readonly AreaNode[];
  markazes: readonly AreaNode[];
  /** مراكزُ مصر مُجمَّعةً — نموذجُ الرئيسية يُرسل إلى `/listings` فلا تعود
   *  إليها محافظةٌ أبداً، والتعاقبُ يقع في المتصفّح. انظر `AreaPicker`. */
  markazesByGov?: Readonly<Record<string, readonly AreaNode[]>>;
  governorate?: string;
  areaId?: string;
}) {
  return (
    <section className="relative overflow-hidden bg-mist text-ink">
      {/* ═══ البانرُ مشهدٌ، والكلامُ فوقه حيّ ═══

          كان نصُّ البانر مطبوعاً داخل الصورة: لا يقرؤه قارئُ الشاشة ولا محرّكُ
          البحث، ولا يُترجَم، ولا يُصحَّح حرفٌ منه إلا بالعودة إلى المصمّم.
          وكان يُكرّر عنوانَ الواجهة تحته، فرسالتان متجاورتان تتنافسان على
          العين في الشاشة الأولى.

          فمُسح من الصورة (طمسٌ على قناعٍ بلون الحرف لا بمستطيلاتٍ عمياء)
          وأُعيد هنا نصّاً. والترتيبُ ترتيبُ البانر نفسِه — الاسمُ، فالدعوى،
          فالبراهينُ الثلاثة — يدخل كلٌّ بعد سابقه، فتقرأ العينُ كما تُقرأ
          الجملة لا كما تُلتقط اللوحة.

          **والحبرُ كحليٌّ لا أبيض**: الطبقةُ تقع على سماءِ غروبٍ فاتحة. */}
      <HeroStage>
        <div className="mx-auto w-full max-w-[64rem] text-center text-title">
          {/* ═══ العلامة بين خيطين ذهبيين ═══
              الخيطُ يرسم حولها إطاراً أفقياً يفصلها عن العنوان تحتها، وهو ما
              يفعله النموذج. ويُرسَم من جهة البداية كما يُخطّ باليد. */}
          <p className="flex items-center justify-center gap-4">
            <Rule />
            <span className="animate-fade font-display text-[clamp(1.75rem,3.6vw,3rem)] font-bold leading-none text-brand">
              مِلْك
            </span>
            <Rule />
          </p>

          <h1 className="mt-4 animate-rise font-display text-[clamp(1.25rem,2.9vw,2.4rem)] font-bold leading-[1.25] text-balance text-title [animation-delay:200ms]">
            بوّابتك للعقار في مصر — كلُّ إعلانٍ{" "}
            <span className="text-brand">من مالكه</span>.
          </h1>

          <p className="mx-auto mt-3 max-w-[64ch] animate-rise text-[clamp(.85rem,1.4vw,1.125rem)] leading-snug font-medium text-ink [animation-delay:360ms]">
            ابحث، وقارِن، واحصل على فرصتك بلا وسيط — بإثبات ملكيةٍ قبل النشر.
          </p>

          {/* ═══ البراهينُ الثلاثة ═══
              كلٌّ أيقونةٌ في مربّعٍ بنفسجيٍّ فاتحٍ وسطرانِ تحتها، يفصل بينها
              خيطٌ رأسيّ — نسَقُ النموذج. والمربّعُ يُثبّت الأيقونةَ فلا تسبح
              في النصّ، ويُبقيها مقروءةً على أيِّ موضعٍ من الصورة. */}
          <ul className="mx-auto mt-7 hidden items-stretch justify-center gap-[clamp(.5rem,1.3vw,1rem)] md:flex">
            {CLAIMS.map((claim, i) => (
              <li
                key={claim.text}
                className="flex animate-rise items-center gap-3 rounded-[12px] border border-hair/70 bg-paper/85 px-4 py-2.5 text-start shadow-[0_10px_26px_-18px_rgb(17_24_39/0.55)] backdrop-blur-[3px]"
                style={{ animationDelay: `${520 + i * 130}ms` }}
              >
                <span
                  className="grid size-10 shrink-0 place-items-center rounded-[9px] bg-brand-wash text-brand"
                  aria-hidden="true"
                >
                  {claim.icon}
                </span>
                <span className="text-[clamp(.7rem,1.05vw,.875rem)] leading-tight font-semibold whitespace-pre-line text-title">
                  {claim.text}
                </span>
              </li>
            ))}
          </ul>
        </div>
      </HeroStage>

      {/* ═══ أداةُ البحث ═══
          على الأرضية الكحلية لا بطاقةً بيضاءَ تطفو فوق صورة. والحقولُ
          مفصولةٌ بخيطٍ منطقيٍّ (`divide-x` يتبع الاتجاه في RTL). */}
      {/* **بطاقةُ البحث تطفو على أسفل الصورة** لا تجلس تحتها — نسَقُ المرجع.
          والسلبيُّ يرفعها فوق حافّة البانر، فتُقرأ البطاقةُ والصورةُ كتلةً
          واحدةً لا شريطين. */}
      <div className="relative z-10 mx-auto -mt-10 max-w-[1180px] px-6 pb-14 lg:-mt-12">
        <form
          action="/listings"
          method="get"
          className="rounded-[16px] border border-hair bg-paper p-2.5 shadow-[0_20px_50px_-24px_rgb(17_24_39/0.45)]"
        >
          <div className="flex flex-col gap-2 lg:flex-row lg:items-stretch">
            {/* حقلُ النصّ الحرّ أوسعُ من غيره: هو الأكثرُ استعمالاً، ويقبل
                رقمَ إعلانٍ يُقال في التليفون كما يقبل اسمَ مكان. */}
            <label className="flex min-h-12 flex-[1.5] min-w-0 items-center gap-2 rounded-[11px] border border-edge bg-paper px-3 text-faint">
              <SearchIcon size={18} />
              <span className="sr-only">ابحث</span>
              <input
                type="search"
                name="q"
                placeholder="رقم الإعلان، أو اسم المركز"
                className="w-full border-0 bg-transparent py-2 text-body text-ink outline-none placeholder:text-faint"
              />
            </label>

            {/* **ينقسمان صفّين على الهاتف**: حقلان متجاوران في عرض 375
                يقصّان اسميهما («اختر المحافظة أو…»)، ورأيتُه. */}
            <div className="flex flex-col flex-[2.6] min-w-0 gap-2 sm:flex-row">
              <AreaPicker
                governorates={governorates}
                markazes={markazes}
                markazesByGov={markazesByGov}
                governorate={governorate}
                areaId={areaId}
                idPrefix="hero"
              />
            </div>

            <label className="flex min-h-12 flex-1 min-w-0 items-center gap-2 rounded-[11px] border border-edge bg-paper px-3 text-faint">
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

            <label className="flex min-h-12 flex-1 min-w-0 items-center gap-2 rounded-[11px] border border-edge bg-paper px-3 text-faint">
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
              className="inline-flex min-h-12 items-center justify-center gap-2 rounded-[11px] bg-brand px-10 text-body font-semibold text-on-dark transition-colors hover:bg-brand-lift focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-brand"
            >
              <SearchIcon size={18} />
              بحث
            </button>
          </div>
        </form>

        {/* سطرُ الثقة بين خيطين كالعلامة فوقه: يُقرأ خاتمةً للشاشة الأولى
            لا حاشيةً منسيّةً تحت البطاقة. */}
        <p className="mt-5 flex items-center justify-center gap-3 text-center text-small text-muted">
          <Rule />
          <span className="flex items-center gap-2">
            <span className="text-amber-deep" aria-hidden="true"><SealIcon size={17} /></span>
            كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط — فلا وسمَ
            تحقُّقٍ على بطاقةٍ دون أخرى.
          </span>
          <Rule />
        </p>
      </div>
    </section>
  );
}

/** خيطٌ ذهبيٌّ يتمدّد في الفراغ المتاح. **لمسةٌ لا فعل**: لا يحمل رابطاً ولا
 *  معنى، ووجودُه في النموذج ليُطوّق العلامةَ وسطرَ الثقة أفقياً. */
function Rule() {
  return (
    <span
      aria-hidden="true"
      className="h-px max-w-[7rem] flex-1 animate-sweep bg-amber-deep/70 [animation-delay:260ms]"
    />
  );
}
