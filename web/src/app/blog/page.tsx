import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = { title: "المدوّنة — مِلْك" };

export default function BlogPage() {
  return (
    <PageShell current="/blog" title="المدوّنة">
      <section className="empty" style={{ marginTop: 22 }}>
        <h2 className="empty__title">لا مقالات بعد</h2>
        <p className="empty__body">
          ستُنشر هنا أدلّةُ الشراء والإيجار في محافظات مصر، وقراءاتٌ في تاريخ
          الأسعار المُلاحَظ على المنصة.
        </p>
        <a className={btnClass()} href="/listings">
          تصفَّح الإعلانات
        </a>
      </section>
    </PageShell>
  );
}
