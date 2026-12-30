import { PageShell } from "@/components/PageShell";

export const metadata = { title: "خدماتنا — مِلْك" };

export default function ServicesPage() {
  return (
    <PageShell
      current="/services"
      title="خدماتنا"
      lead="ما تقدمه المنصة اليوم للباحث وللمالك."
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">للباحث</h2>
          <p className="card__body">
            تصفح إعلانات ملاك موثقين، وحفظ بحث ينبهك عند أول إعلان
            مطابق، وتاريخ سعر ملاحظ على كل عقار.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">للمالك</h2>
          <p className="card__body">
            بوابة إثبات ملكية مجانية المراجعة، ونشر بعد القبول، ورسائل
            داخل المنصة بلا كشف رقمك.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">للمطور</h2>
          <p className="card__body">
            تحقق كيان لمرة واحدة، ثم نشر وحدات المشروع في قسم منفصل عن
            إعلانات الملاك.
          </p>
        </article>
      </div>
    </PageShell>
  );
}
