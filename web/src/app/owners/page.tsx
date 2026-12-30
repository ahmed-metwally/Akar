import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = {
  title: "مالك عقار",
  description: "اعرض وحدتك بنفسك على مِلْك. المراجعة مجانية، والتحصيل بعد القبول.",
};

export default function OwnersPage() {
  return (
    <PageShell
      current="/owners"
      title="مالك عقار"
      lead="تعرض وحدتك بنفسك، بلا وسيط يقف بينك وبين الباحث. والمنصة تطلب منك إثباتا لأنها تمنع غيرك من عرض عقارك."
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <div className="card__step-num">١</div>
          <h2 className="card__title">تثبت هويتك مرة واحدة</h2>
          <p className="card__body">
            بطاقة وتحقق حي. تؤخذ مرة لحسابك كله، لا مع كل عقار. والمستندات
            محفوظة مشفرة بمعزل عن بيانات التطبيق، لا يراها إلا المراجع
            المسمى، وكل قراءة لها تسجل.
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٢</div>
          <h2 className="card__title">تثبت ملكية كل عقار</h2>
          <p className="card__body">
            مستند أساسي — سند مسجل، أو حكم صحة ونفاذ، أو إعلام وراثة، أو
            عقد عرفي، أو توكيل خاص بالعقار. <strong>ولا يطلب عداد.</strong>
          </p>
        </article>
        <article className="card card--step">
          <div className="card__step-num">٣</div>
          <h2 className="card__title">يراجعها إنسان</h2>
          <p className="card__body">
            يطابق الاسم آليا حيث يصح، ويحال ما عداه إلى مراجع يكتب
            القاعدة التي حكم بها. <strong>ولا رفض آلي في هذا المسار بالمرة.</strong>
          </p>
        </article>
      </div>

      <div className="grid grid--3" style={{ marginTop: 18 }}>
        <article className="card card--step">
          <h2 className="card__title">السند باسم غيرك؟</h2>
          <p className="card__body">
            الميراث والشراء بعقد عرفي قديم يتركان الورقة باسم غير صاحبها
            اليوم — وهو في مصر القاعدة لا الاستثناء. فيحال ما لا تطابقه الآلة
            إلى مراجع يراه، <strong>ولا يرفض لأنها لم تطابقه.</strong>
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">المراجعة مجانية</h2>
          <p className="card__body">
            لا يطلب منك شيء قبل المراجعة. والتحصيل <strong>بعد القبول</strong>،
            فلا توجد حالة «مدفوع ومرفوض» في هذه المنصة أصلا — ولا مسار
            استرداد لأنها لا تنشأ. <strong>ورسم واحد للبيع والإيجار سواء</strong>:
            هو ثمن المراجعة لا نسبة من الصفقة، والمسار واحد في الحالين.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">رقمك لك</h2>
          <p className="card__body">
            لا يعرض رقمك في الفهرس ولا على بطاقة. وإن أذنت بواتساب على
            إعلان، يصل الرقم <strong>لباحث مسجل وحده</strong> حين يضغط
            — لا لكل من يتصفح. والإذن لكل إعلان على حدة، وتسحبه متى
            شئت.
          </p>
        </article>
      </div>

      {/* **وما لا تشهد به المنصةُ يُقال** (MELK-0052): ثماني وثائقَ استشاريةٍ
          اقترحت مندوباً يعاين، وشارةَ «تم الفحص». وصمتُ الصفحة عن ذلك يجعل
          الباحثَ يفترض ما لم يُقَل، والمالكَ يَعِد بما لا تضمنه. */}
      <article className="card card--step" style={{ marginTop: 18 }}>
        <h2 className="card__title">وما لا تشهد به المنصة</h2>
        <p className="card__body">
          شهادتنا على <strong>الورق</strong>: هوية تثبت مرة، ودليل ملكية
          يراجعه مراجع مسمى عن بعد. <strong>ولا أحد يزور العقار</strong> —
          فلا سلامة مبنى، ولا مطابقة حدود أرض، ولا صدق صورة، ولا شارة
          «تم الفحص» على إعلان دون آخر.
        </p>
      </article>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">جاهز تعرض؟</h2>
          <p className="ctaband__body">
            ابدأ بحسابك، ثم أضف عقارك وقدم إثباته.
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href="/register">ابدأ الآن</a>
      </div>
    </PageShell>
  );
}
