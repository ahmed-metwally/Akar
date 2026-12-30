import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = {
  title: "مطور عقاري",
  description: "قسم المشاريع على مِلْك: فهرس مستقل لوحدات المطورين، لا يختلط بإعلانات الملاك.",
};

/**
 * قسمُ المطوّرين (MELK-0012) **لم تُبنَ بياناتُه بعد**: العمودُ `seller_type`
 * في القاعدة، والفهرسُ الثاني والاشتراكُ والبوّابةُ على مستوى المشروع لم
 * تُبنَ. فالصفحةُ تشرح وتفتح بابَ تسجيلِ اهتمام، **ولا تعرض وحداتٍ وهمية**:
 * كتالوجٌ مُختلَق يُعلّم زائرَه أن ما على المنصة غيرُ حقيقي.
 */
export default function DevelopersPage() {
  return (
    <PageShell
      current="/developers"
      title="مطور عقاري"
      lead="قسم مستقل لمشاريع المطورين ووحداتها، منفصل عن إعلانات الملاك — فالسوقان مختلفان، وخلطهما يضلل الباحث في الاثنين."
    >
      <p className="card__body" style={{ fontSize: 15, maxWidth: "70ch", marginTop: 4 }}>
        <strong>القسم قيد البناء، ولا وحدات معروضة فيه اليوم.</strong> وهذه
        الصفحة تشرح شكله حتى يفتح.
      </p>

      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">الدليل على المشروع لا على الوحدة</h2>
          <p className="card__body">
            المالك يثبت ملكية وحدته؛ والمطور يثبت مشروعه مرة واحدة
            وتنشر وحداته تحته. فلا يطلب منه إثبات لكل شقة.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">فهرس ثان لا قائمة مختلطة</h2>
          <p className="card__body">
            وحدات المشاريع لا تظهر في خلاصة الملاك ولا تزاحمها. والباحث
            يعرف أين هو، ووسيط السعر لا يختلط بين سوقين.
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">لا ترتيب يشترى</h2>
          <p className="card__body">
            الظهور في قسم المشاريع لا يغير ترتيب نتائج الباحث عن عقار.
            وهذا قرار مقر لا سياسة تسعير قابلة للمراجعة.
          </p>
        </article>
      </div>

      <div className="ctaband" style={{ marginTop: 26 }}>
        <div>
          <h2 className="ctaband__title">مطور وتريد أن تخطر عند الفتح؟</h2>
          <p className="ctaband__body">
            اترك بيانات شركتك، ونتواصل معك حين يفتح القسم.
          </p>
        </div>
        <a className={btnClass("accent", "lg")} href="/contact?topic=developer">سجل اهتمامك</a>
      </div>
    </PageShell>
  );
}
