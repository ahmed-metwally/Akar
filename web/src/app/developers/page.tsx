import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";
import { localHref } from "@/lib/i18n/locale";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return {
    title: t("مطور عقاري"),
    description: t("قسم المشاريع على مِلْك: فهرس مستقل لوحدات المطورين، لا يختلط بإعلانات الملاك."),
  };
}

/**
 * قسمُ المطوّرين (MELK-0012) **لم تُبنَ بياناتُه بعد**: العمودُ `seller_type`
 * في القاعدة، والفهرسُ الثاني والاشتراكُ والبوّابةُ على مستوى المشروع لم
 * تُبنَ. فالصفحةُ تشرح وتفتح بابَ تسجيلِ اهتمام، **ولا تعرض وحداتٍ وهمية**:
 * كتالوجٌ مُختلَق يُعلّم زائرَه أن ما على المنصة غيرُ حقيقي.
 */
export default async function DevelopersPage() {
  const { t, locale } = await getT();
  return (
    <PageShell
      current="/developers"
      title={t("مطور عقاري")}
      lead={t("قسم مستقل لمشاريع المطورين ووحداتها، منفصل عن إعلانات الملاك — فالسوقان مختلفان، وخلطهما يضلل الباحث في الاثنين.")}
    >
      <p className="card__body" style={{ fontSize: 15, maxWidth: "70ch", marginTop: 4 }}>
        <strong>{t("القسم قيد البناء، ولا وحدات معروضة فيه اليوم.")}</strong>{" "}
        {t("وهذه الصفحة تشرح شكله حتى يفتح.")}
      </p>

      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">{t("الدليل على المشروع لا على الوحدة")}</h2>
          <p className="card__body">
            {t("المالك يثبت ملكية وحدته؛ والمطور يثبت مشروعه مرة واحدة وتنشر وحداته تحته. فلا يطلب منه إثبات لكل شقة.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("فهرس ثان لا قائمة مختلطة")}</h2>
          <p className="card__body">
            {t("وحدات المشاريع لا تظهر في خلاصة الملاك ولا تزاحمها. والباحث يعرف أين هو، ووسيط السعر لا يختلط بين سوقين.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("لا ترتيب يشترى")}</h2>
          <p className="card__body">
            {t("الظهور في قسم المشاريع لا يغير ترتيب نتائج الباحث عن عقار. وهذا قرار مقر لا سياسة تسعير قابلة للمراجعة.")}
          </p>
        </article>
      </div>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">{t("مطور وتريد أن تخطر عند الفتح؟")}</h2>
          <p className="ctaband__body">
            {t("اترك بيانات شركتك، ونتواصل معك حين يفتح القسم.")}
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href={localHref(locale, "/contact?topic=developer")}>
          {t("سجل اهتمامك")}
        </a>
      </div>
    </PageShell>
  );
}
