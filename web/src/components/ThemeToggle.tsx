"use client";

import { useEffect, useState } from "react";
import { useT } from "@/lib/i18n/client";

type Theme = "light" | "dark";

/** مفتاحُ الوضع الفاتح والداكن.
 *
 *  **الاختيارُ يُطبَّق قبل أولِ رسم** بسكربتٍ صغيرٍ في `layout.tsx`، لا هنا:
 *  مكوّنُ العميل يعمل بعد الترطيب، ولو انتظرناه لرأى مستخدمُ الوضع الداكن
 *  ومضةً بيضاءَ في كلِّ تنقُّل — وهي من أسوأ ما يُرى في المواقع الداكنة.
 *  فمهمّةُ هذا المكوّن أن يُبدّل ويحفظ، لا أن يُطبّق أولَ مرة.
 *
 *  **ويبدأ من تفضيل النظام** ثم يحترم اختيارَ المستخدم إن اختار: من ضبط
 *  جهازَه كلَّه داكناً لا يُسأل مرةً أخرى.
 */
export function ThemeToggle() {
  const { t } = useT();
  const [theme, setTheme] = useState<Theme | null>(null);

  useEffect(() => {
    const current = document.documentElement.dataset.theme;
    setTheme(current === "dark" ? "dark" : "light");
  }, []);

  function flip() {
    const next: Theme = theme === "dark" ? "light" : "dark";
    setTheme(next);
    document.documentElement.dataset.theme = next;
    try {
      localStorage.setItem("melk-theme", next);
    } catch {
      // التخزينُ قد يكون ممنوعاً (تصفُّحٌ خاصّ). والتبديلُ يبقى عاملاً للجلسة.
    }
  }

  // **قبل معرفة الوضع يُحجَز الموضعُ ولا يُرسَم رمز**: رسمُ رمزٍ ثم تبديلُه
  // بعد الترطيب وميضٌ ثانٍ. والعرضُ محجوزٌ كي لا يقفز الشريط.
  const label = theme === "dark" ? t("التحول إلى الوضع الفاتح") : t("التحول إلى الوضع الداكن");

  return (
    <button
      type="button"
      onClick={flip}
      aria-label={label}
      title={label}
      className="flex size-6 items-center justify-center rounded-[4px] text-current transition-opacity hover:opacity-70 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-current"
    >
      {theme === null ? (
        <span className="block size-3.5" aria-hidden="true" />
      ) : theme === "dark" ? (
        // شمسٌ: الضغطُ يُعيد الفاتح
        <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" aria-hidden="true">
          <circle cx="12" cy="12" r="4" />
          <path d="M12 2v2M12 20v2M2 12h2M20 12h2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M19.1 4.9l-1.4 1.4M6.3 17.7l-1.4 1.4" />
        </svg>
      ) : (
        // هلالٌ: الضغطُ يُدخل الداكن
        <svg viewBox="0 0 24 24" width="15" height="15" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" aria-hidden="true">
          <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" />
        </svg>
      )}
    </button>
  );
}
