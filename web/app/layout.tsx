import type { Metadata } from "next";
import "./globals.css";

// عربيٌّ من اليمين لليسار **أصلاً لا إضافةً لاحقة**: الاتجاه على عنصر الجذر،
// فكلُّ ما يُضاف بعده يرث الاتجاه بدل أن يُصحَّح كلٌّ على حدة (MELK-0029).
export const metadata: Metadata = {
  title: "مِلْك — سوق العقارات في الشرقية",
  description:
    "منصةٌ يعرض فيها المالك عقاره ويصل إليه الباحث مباشرةً، بلا وسيط.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ar" dir="rtl">
      <body>{children}</body>
    </html>
  );
}
