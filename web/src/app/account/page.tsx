import { PageShell } from "@/components/PageShell";
import { btnClass } from "@/components/Btn";

export const metadata = { title: "حسابي — مِلْك" };

export default function AccountPage() {
  return (
    <PageShell current="/account" title="الدخول والتسجيل">
      <section className="empty" style={{ marginTop: 22 }}>
        <h2 className="empty__title">التسجيل قيدَ الإعداد</h2>
        <p className="empty__body">
          التسجيلُ برقم موبايل ورمزٍ لمرة واحدة، ثم بوّابةُ إثبات الملكية لمن
          يريد النشر. وحتى تُفتح، التصفُّحُ لا يحتاج حساباً.
        </p>
        <a className={btnClass()} href="/listings">
          تصفَّح الإعلانات
        </a>
      </section>
    </PageShell>
  );
}
