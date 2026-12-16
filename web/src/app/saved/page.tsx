import { AppShell } from "@/components/AppShell";
import { SHARQIA_MARKAZ } from "@/lib/markaz";

// مخرجُ حالة «لا نتائج» (MELK-0011) لا يصحّ أن يكون رابطاً مكسوراً. وحفظُ البحث
// نفسه في تذكرة 13، فالصفحةُ تقول ما هي عليه الآن بلا ادّعاء.

export default function SavedSearchesPage() {
  return (
    <AppShell
      current="/saved"
      purpose="sale"
      markazOptions={SHARQIA_MARKAZ}
      crumb="بحثي المحفوظ"
    >
      <section className="empty">
        <h1 className="empty__title">بحثي المحفوظ</h1>
        <p className="empty__body">
          حفظُ البحث والتنبيهُ عند أول إعلانٍ مطابق قيدَ الإعداد. حتى يفتح،
          تصفَّح المعروض الآن.
        </p>
        <a className="btn" href="/listings">
          تصفَّح الإعلانات
        </a>
      </section>
    </AppShell>
  );
}
