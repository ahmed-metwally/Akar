import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = {
  title: "مالكُ عقار",
  description: "اعرض وحدتك بنفسك على مِلْك. المراجعةُ مجانية، والتحصيلُ بعد القبول.",
};

export default function OwnersPage() {
  return (
    <PageShell
      current="/owners"
      title="مالكُ عقار"
      lead="تعرض وحدتك بنفسك، بلا وسيطٍ يقف بينك وبين الباحث. والمنصةُ تطلب منك إثباتاً لأنها تمنع غيرَك من عرض عقارك."
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <div className="card__step-num">١</div>
          <h2 className="card__title">تُثبت هويتك مرةً واحدة</h2>
          <p className="card__body">
            بطاقةٌ وتحقّقٌ حيّ. تُؤخذ مرةً لحسابك كلِّه، لا مع كل عقار. والمستنداتُ
            محفوظةٌ مشفّرةً بمعزلٍ عن بيانات التطبيق، لا يراها إلا المراجِع
            المسمّى، وكلُّ قراءةٍ لها تُسجَّل.
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٢</div>
          <h2 className="card__title">تُثبت ملكيةَ كلِّ عقار</h2>
          <p className="card__body">
            مستندٌ أساسيّ — سندٌ مسجّل، أو حكمُ صحةٍ ونفاذ، أو إعلامُ وراثة، أو
            عقدٌ عرفيّ، أو توكيلٌ خاصٌّ بالعقار — ومعه ملكيةُ عدّادٍ واحد: كهرباء
            أو غاز أو مياه.
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٣</div>
          <h2 className="card__title">يُراجعها إنسان</h2>
          <p className="card__body">
            يُطابَق الاسمُ آلياً حيث يَصحّ، ويُحال ما عداه إلى مراجِعٍ يكتب
            القاعدة التي حكم بها. <strong>ولا رفضَ آليَّ في هذا المسار بالمرة.</strong>
          </p>
        </article>
      </div>

      <div className="grid grid--3" style={{ marginTop: 18 }}>
        <article className="card card--step">
          <h2 className="card__title">العدّادُ باسم غيرك؟</h2>
          <p className="card__body">
            عدمُ نقل العدّاد في مصر هو القاعدة لا الاستثناء. فيُقبل العدّادُ باسم
            الأب أو الأم أو الأخ أو الابن أو الموكِّل — وما لم تُطابقه الآلةُ
            يراه إنسان، ولا يُرفض لأنها لم تُطابقه.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">المراجعةُ مجانية</h2>
          <p className="card__body">
            لا يُطلب منك شيءٌ قبل المراجعة. والتحصيلُ <strong>بعد القبول</strong>،
            فلا توجد حالةُ «مدفوعٌ ومرفوض» في هذه المنصة أصلاً — ولا مسارَ
            استردادٍ لأنها لا تنشأ.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">رقمُك لك</h2>
          <p className="card__body">
            لا يُعرض رقمُ تليفونك على أي صفحة. التواصلُ داخل المنصة، ومشاركةُ
            الرقم قرارُك أنت في كل مرة.
          </p>
        </article>
      </div>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">جاهزٌ تعرض؟</h2>
          <p className="ctaband__body">
            ابدأ بحسابك، ثم أضف عقارك وقدّم إثباته.
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href="/account">ابدأ الآن</a>
      </div>
    </PageShell>
  );
}
