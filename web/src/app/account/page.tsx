import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = { title: "حسابي — مِلْك" };

/**
 * **الصفحةُ كانت تقول «التسجيل قيدَ الإعداد» بعد أن نزل التسجيل** (تذكرة 252
 * و65). وبابٌ يقول إنه مغلقٌ وهو مفتوحٌ أسوأُ من بابٍ مغلق: من يقرؤه ينصرف.
 *
 * **وما يبقى مغلقاً يُقال باسمه**: لوحةُ الحساب — إعلاناتي وحالتُها — لم
 * تُبنَ بعد. فالصفحةُ تفتح ما فُتح وتُسمّي ما لم يُفتح، ولا تَعِد بأحدهما
 * باسم الآخر.
 */
export default function AccountPage() {
  return (
    <PageShell current="/account" title="الدخول والتسجيل">
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <div className="card__step-num">١</div>
          <h2 className="card__title">سجِّل برقم موبايلك</h2>
          <p className="card__body">
            رقمٌ ورمزٌ لمرةٍ واحدة. والاسمُ رباعيٌّ كما في البطاقة — لأنه ما
            يُطابَق عليه دليلُ الملكية بعد ذلك.
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٢</div>
          <h2 className="card__title">أثبت هويتك مرةً</h2>
          <p className="card__body">
            بطاقةٌ وتحقّقٌ حيّ، لحسابك كلِّه لا مع كل عقار. والمستنداتُ بمعزلٍ
            عن بيانات التطبيق، لا يراها إلا المراجِعُ المسمّى.
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٣</div>
          <h2 className="card__title">ثم اعرض عقارك</h2>
          <p className="card__body">
            دليلُ ملكيةٍ لكلِّ عقار، ومراجعةٌ بشرية، والتحصيلُ بعد القبول.
            والتفصيلُ في صفحة <a href="/owners">مالك عقار</a>.
          </p>
        </article>
      </div>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">ابدأ بحسابك</h2>
          <p className="ctaband__body">
            دقيقةٌ واحدة. ولوحةُ «إعلاناتي وحالتُها» قيدَ الإعداد، فحتى تُفتح
            تصلك حالةُ المراجعة على رقمك.
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href="/register">سجِّل الآن</a>
      </div>
    </PageShell>
  );
}
