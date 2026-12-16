import { PageShell } from "@/components/PageShell";

export const metadata = { title: "تواصل معنا — مِلْك" };

export default function ContactPage() {
  return (
    <PageShell
      current="/contact"
      title="تواصل معنا"
      lead="للاستفسار عن المنصة أو الإبلاغ عن إعلان."
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">الإبلاغ عن إعلان</h2>
          <p className="card__body">
            كلُّ إعلانٍ عليه زرُّ إبلاغ يصل المراجِع مباشرةً. وهو أسرعُ طريقٍ
            لإخراج إعلانٍ مخالف.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">مشكلةٌ في التحقّق</h2>
          <p className="card__body">
            إن رُفض إثباتُ ملكيتك، يصلك سببٌ قابلٌ للتصرّف ويمكنك التقديم من
            جديد بورقٍ أفضل.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">قناةُ التواصل</h2>
          <p className="card__body">
            الرسائلُ داخل المنصة هي القناة المعتمدة. ونموذجُ التواصل العام
            يُفتح مع تذكرة الرسائل.
          </p>
        </article>
      </div>
    </PageShell>
  );
}
