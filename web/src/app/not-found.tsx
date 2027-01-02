import type { Metadata } from "next";
import { TopBar } from "@/components/TopBar";
import { localHref } from "@/lib/i18n/locale";
import { getT } from "@/lib/i18n/server";

/**
 * صفحةُ «غير موجود» بالعربية.
 *
 * **وبغيرها يُسلَّم مستندُ Next الافتراضي**: `<html id="__next_error__">` بلا
 * `lang="ar"` ولا `dir="rtl"` و«This page could not be found» بالإنجليزية —
 * جُرِّب على رابطِ إعلانٍ غيرِ موجود. وهي تُرسَم داخل التخطيط الجذر، فالاتجاهُ
 * واللغةُ منه (`layout.tsx`)، ولا يلزم `global-not-found` ما دام التخطيطُ واحداً.
 */
export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return {
    title: t("الصفحة غير موجودة — مِلْك"),
    robots: { index: false, follow: true },
  };
}

export default async function NotFound() {
  const { t, locale } = await getT();
  return (
    <>
      <TopBar current="/" />
      <main className="page">
        <section className="empty">
          <h1 className="empty__title">{t("لا شيء على هذا الرابط")}</h1>
          <p className="empty__body">
            {t("قد يكون الإعلان قد أرشف، أو الرابط ناقصا. والمعروض كله في صفحة الإعلانات.")}
          </p>
          <a className="btn" href={localHref(locale, "/listings")}>
            {t("تصفح الإعلانات")}
          </a>
        </section>
      </main>
    </>
  );
}
