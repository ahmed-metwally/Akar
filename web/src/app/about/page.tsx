import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: t("عن مِلْك") };
}

export default async function AboutPage() {
  const { t } = await getT();
  return (
    <PageShell
      current="/about"
      title={t("عن مِلْك")}
      lead={t("سوق عقارات في مصر، هدفه أن يعرض المالك عقاره للباحث مباشرة بأقل وسيط ممكن.")}
    >
      <div className="grid grid--3" style={{ marginTop: 22 }}>
        <article className="card card--step">
          <h2 className="card__title">{t("لماذا بنيت")}</h2>
          <p className="card__body">
            {t("السمسار يعرض عقارا لا يملكه مقابل عائد على الوساطة. وبعده عن هذه المنصة ليس ميزة فيها، بل سبب وجودها.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("ما الذي يثبت")}</h2>
          <p className="card__body">
            {t("هوية المعلن مرة واحدة، وملكية كل عقار على حدة: مستند أساسي يراجعه إنسان ويكتب القاعدة التي حكم بها.")}
          </p>
        </article>
        <article className="card card--step">
          <h2 className="card__title">{t("ما لا نفعله")}</h2>
          <p className="card__body">
            {t("لا نعرض أرقام تليفونات، ولا ننشر إعلانات مصطنعة، ولا نرتب النتائج بمقابل مدفوع ولا باكتمال البيانات.")}
          </p>
        </article>
      </div>
    </PageShell>
  );
}
