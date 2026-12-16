import type { Metadata, Viewport } from "next";

// خطٌّ عربيٌّ مستضافٌ ذاتياً من حزمةٍ على npm: لا نداءَ لطرفٍ ثالث وقتَ العرض،
// ولا اعتمادَ على الشبكة وقتَ البناء.
import "@fontsource/ibm-plex-sans-arabic/400.css";
import "@fontsource/ibm-plex-sans-arabic/500.css";
import "@fontsource/ibm-plex-sans-arabic/600.css";
import "@fontsource/cairo/600.css";
import "@fontsource/cairo/700.css";
import "./globals.css";

// عربيٌّ من اليمين لليسار أصلاً لا إضافةً لاحقة (تذكرة 03).
export const metadata: Metadata = {
  title: "مِلْك — العقار من صاحبه إلى صاحبه",
  description:
    "عقاراتٌ معروضة من ملّاكها مباشرةً في محافظة الشرقية، بإثبات ملكيةٍ مُراجَع، والتواصلُ داخل المنصة.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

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
