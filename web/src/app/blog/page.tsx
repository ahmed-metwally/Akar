import type { Metadata } from "next";
import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";
import { localHref } from "@/lib/i18n/locale";
import { getT } from "@/lib/i18n/server";

export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return { title: t("المدونة — مِلْك") };
}

export default async function BlogPage() {
  const { t, locale } = await getT();
  return (
    <PageShell current="/blog" title={t("المدونة")}>
      <section className="empty" style={{ marginTop: 22 }}>
        <h2 className="empty__title">{t("لا مقالات بعد")}</h2>
        <p className="empty__body">
          {t("ستنشر هنا أدلة الشراء والإيجار في محافظات مصر، وقراءات في تاريخ الأسعار الملاحظ على المنصة.")}
        </p>
        <a className={btnClass()} href={localHref(locale, "/listings")}>
          {t("تصفح الإعلانات")}
        </a>
      </section>
    </PageShell>
  );
}
