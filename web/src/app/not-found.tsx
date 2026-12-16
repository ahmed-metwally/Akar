import type { Metadata } from "next";
import { TopBar } from "@/components/TopBar";

/**
 * صفحةُ «غير موجود» بالعربية.
 *
 * **وبغيرها يُسلَّم مستندُ Next الافتراضي**: `<html id="__next_error__">` بلا
 * `lang="ar"` ولا `dir="rtl"` و«This page could not be found» بالإنجليزية —
 * جُرِّب على رابطِ إعلانٍ غيرِ موجود. وهي تُرسَم داخل التخطيط الجذر، فالاتجاهُ
 * واللغةُ منه (`layout.tsx`)، ولا يلزم `global-not-found` ما دام التخطيطُ واحداً.
 */
export const metadata: Metadata = {
  title: "الصفحةُ غيرُ موجودة — مِلْك",
  robots: { index: false, follow: true },
};

export default function NotFound() {
  return (
    <>
      <TopBar current="/" />
      <main className="page">
        <section className="empty">
          <h1 className="empty__title">لا شيءَ على هذا الرابط</h1>
          <p className="empty__body">
            قد يكون الإعلانُ قد أُرشف، أو الرابطُ ناقصاً. والمعروضُ كلُّه في
            صفحة الإعلانات.
          </p>
          <a className="btn" href="/listings">
            تصفَّح الإعلانات
          </a>
        </section>
      </main>
    </>
  );
}
