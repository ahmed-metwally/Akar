import type { AreaNode } from "@/lib/api/areas";
import type { Purpose } from "@/lib/display";
import { BUDGET_BANDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { AreaPicker } from "./AreaPicker";
import { CashIcon, HomeIcon, ScaleIcon, SearchIcon, ShieldIcon } from "./icons";
import { btnClass } from "./Btn";
import { HeroVideo } from "./HeroVideo";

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
      <HeroVideo>
        <div className="mx-auto w-full max-w-[72%] text-center text-navy-deep">
          <p className="animate-fade font-display text-[clamp(1.4rem,3.4vw,2.9rem)] font-bold leading-none">
            مِلْك
            {/* الانسيابةُ الذهبيةُ تُرسَم من جهة البداية كما تُخطّ باليد. */}
            <span
              aria-hidden="true"
              className="mx-auto mt-2 block h-[0.12em] w-[2.4em] origin-[100%_50%] animate-sweep rounded-full bg-gold-deep [animation-delay:260ms]"
            />
          </p>

          <h1 className="mt-[0.55em] animate-rise font-display text-[clamp(1rem,2.4vw,2rem)] font-bold leading-[1.3] text-balance [animation-delay:200ms]">
            بوّابتك للعقار في مصر — كلُّ إعلانٍ{" "}
            <span className="text-gold-deep">من مالكه</span>.
          </h1>

          <p className="mx-auto mt-[0.6em] max-w-[62ch] animate-rise text-[clamp(.68rem,1.2vw,1rem)] leading-snug text-navy-deep/85 [animation-delay:360ms]">
            ابحث، وقارِن، واحصل على فرصتك بلا وسيط — بإثبات ملكيةٍ قبل النشر.
          </p>

          <ul className="mx-auto mt-[1.2em] hidden justify-center gap-[clamp(.9rem,3vw,3.2rem)] md:flex">
            {CLAIMS.map((claim, i) => (
              <li
                key={claim.text}
                className="flex animate-rise flex-col items-center gap-1.5 text-[clamp(.58rem,.95vw,.8125rem)] font-semibold leading-tight whitespace-pre-line"
                style={{ animationDelay: `${520 + i * 130}ms` }}
              >
                <span className="text-gold-deep" aria-hidden="true">{claim.icon}</span>
                {claim.text}
              </li>
            ))}
          </ul>
        </div>
      </HeroVideo>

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
          className="border border-hair bg-paper p-2 shadow-[0_18px_44px_-20px_rgb(11_31_51/0.45)]"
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
                markazesByGov={markazesByGov}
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
              className="min-h-12 rounded-card bg-gold px-10 text-body font-semibold text-navy-deep transition-colors hover:bg-gold-deep focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-navy"
            >
              بحث
            </button>
          </div>
        </form>

        <p className="mt-3 text-center text-small text-muted">
          كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط — فلا وسمَ
          تحقُّقٍ على بطاقةٍ دون أخرى.
        </p>
      </div>
    </section>
  );
}
