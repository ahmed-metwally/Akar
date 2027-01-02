import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: t("تواصل معنا — مِلْك") };
}

export default async function ContactPage() {
  const { t } = await getT();
  return (
    <PageShell
      current="/contact"
      title={t("تواصل معنا")}
      lead={t("للاستفسار عن المنصة أو الإبلاغ عن إعلان.")}
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">{t("الإبلاغ عن إعلان")}</h2>
          <p className="card__body">
            {t("كل إعلان عليه زر إبلاغ يصل المراجع مباشرة. وهو أسرع طريق لإخراج إعلان مخالف.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("مشكلة في التحقق")}</h2>
          <p className="card__body">
            {t("إن رفض إثبات ملكيتك، يصلك سبب قابل للتصرف ويمكنك التقديم من جديد بورق أفضل.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("قناة التواصل")}</h2>
          <p className="card__body">
            {t("الرسائل داخل المنصة هي القناة المعتمدة. ونموذج التواصل العام يفتح مع تذكرة الرسائل.")}
          </p>
        </article>
      </div>
    </PageShell>
  );
}
