import type { Metadata, Viewport } from "next";
import "./globals.css";

// عربيٌّ من اليمين لليسار أصلاً لا إضافةً لاحقة (تذكرة 03).
export const metadata: Metadata = {
  title: "مِلْك — العقار من صاحبه إلى صاحبه",
  description:
    "عقاراتٌ معروضة من ملّاكها مباشرةً في محافظة الشرقية، بإثبات ملكيةٍ مُراجَع.",
};

// موبايل أولاً: الشريحةُ الغالبة في السوق أجهزةُ أندرويد المتوسطة.
export const viewport: Viewport = {
  width: "device-width",
  initialScale: 1,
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
