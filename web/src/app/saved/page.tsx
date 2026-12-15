import { ShellBar } from "@/components/ShellBar";
import { TabBar } from "@/components/TabBar";

// مخرجُ حالة «لا نتائج» (MELK-0011) لا يصحّ أن يكون رابطاً مكسوراً: الوعدُ
// المعروض على الباحث يُحفظ هنا. وحفظُ البحث نفسه في تذكرة 13، فالصفحةُ تقول
// ما هي عليه الآن بلا ادّعاء.

export default function SavedSearchesPage() {
  return (
    <div className="app">
      <ShellBar crumb="بحثي المحفوظ" />

      <main className="content">
        <section className="notice">
          <h1 className="notice__title">بحثي المحفوظ</h1>
          <p className="notice__body">
            حفظُ البحث والتنبيهُ عند أول إعلانٍ مطابق قيدَ الإعداد. حتى يفتح،
            تصفَّح المعروض الآن.
          </p>
          <a className="btn" href="/">
            عُد إلى التصفُّح
          </a>
        </section>
      </main>

      <TabBar current="/saved" />
    </div>
  );
}
