import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: t("خدماتنا — مِلْك") };
}

export default async function ServicesPage() {
  const { t } = await getT();
  return (
    <PageShell
      current="/services"
      title={t("خدماتنا")}
      lead={t("ما تقدمه المنصة اليوم للباحث وللمالك.")}
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">{t("للباحث")}</h2>
          <p className="card__body">
            {t("تصفح إعلانات ملاك موثقين، وحفظ بحث ينبهك عند أول إعلان مطابق، وتاريخ سعر ملاحظ على كل عقار.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("للمالك")}</h2>
          <p className="card__body">
            {t("بوابة إثبات ملكية مجانية المراجعة، ونشر بعد القبول، ورسائل داخل المنصة بلا كشف رقمك.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("للمطور")}</h2>
          <p className="card__body">
            {t("تحقق كيان لمرة واحدة، ثم نشر وحدات المشروع في قسم منفصل عن إعلانات الملاك.")}
          </p>
        </article>
      </div>
    </PageShell>
  );
}
