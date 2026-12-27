import type { Metadata, Viewport } from "next";
import { Suspense } from "react";

import VisitTracker from "@/components/VisitTracker";

// خطٌّ عربيٌّ مستضافٌ ذاتياً من حزمةٍ على npm: لا نداءَ لطرفٍ ثالث وقتَ العرض،
// ولا اعتمادَ على الشبكة وقتَ البناء.
// Noto Kufi Arabic: مفتوحُ المصدر برخصة SIL، مستضافٌ عندنا لا من شبكة خطوطٍ
// خارجية — فلا طلبٌ إلى نطاقٍ ثالث على كل زيارة، ولا يسقط النصُّ إن سقط ذلك
// النطاق. وأوزانُه الثلاثة هي ما تستعمله الصفحات، ولا رابعَ يُحمَّل بلا داعٍ.
/* **خطّان ولكلٍّ عملُه**: الكوفيُّ للعناوين — هندسيٌّ لافتٌ يصنع الهوية،
   وهو خطُّ المنصة الرسمية المصرية فيألفه القارئ المصري. وPlex Arabic للمتن
   والبيانات — الكوفيُّ أعرضُ وأبطأُ قراءةً في الصفوف الكثيفة، وصفُّ بياناتٍ
   مكتوبٌ به يُقرأ عنواناً مكرّراً لا معلومة. */
import "@fontsource/inter/400.css";
import "@fontsource/inter/500.css";
import "@fontsource/inter/600.css";
import "@fontsource/inter/700.css";
import "@fontsource/ibm-plex-sans-arabic/400.css";
import "@fontsource/ibm-plex-sans-arabic/500.css";
import "@fontsource/ibm-plex-sans-arabic/600.css";
import "@fontsource/ibm-plex-sans-arabic/700.css";
import "@fontsource/noto-kufi-arabic/400.css";
import "@fontsource/noto-kufi-arabic/500.css";
import "@fontsource/noto-kufi-arabic/700.css";
import "./globals.css";

// عربيٌّ من اليمين لليسار أصلاً لا إضافةً لاحقة (تذكرة 03).
export const metadata: Metadata = {
  title: "مِلْك — العقار من صاحبه إلى صاحبه",
  description:
    "عقاراتٌ معروضة من ملّاكها مباشرةً في محافظات مصر، بإثبات ملكيةٍ مُراجَع، والتواصلُ داخل المنصة.",
};

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="ar" dir="rtl" suppressHydrationWarning>
      <head>
        {/* **الوضعُ يُطبَّق قبل أولِ رسم.** مكوّنُ العميل يعمل بعد الترطيب،
            ولو انتظرناه لرأى مستخدمُ الوضع الداكن ومضةً بيضاءَ في كلِّ
            تنقُّل. وهذا السطرُ يقرأ اختيارَه المحفوظ، فتفضيلَ نظامِه، ويضع
            السمةَ على الجذر قبل أن يُرسَم شيء. */}
        <script
          dangerouslySetInnerHTML={{
            __html:
              "(function(){try{var t=localStorage.getItem('melk-theme');" +
              "if(!t)t=matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light';" +
              "document.documentElement.dataset.theme=t;}catch(e){}})()",
          }}
        />
      </head>
      <body>
        {children}
        {/* **قياسُ الزيارة (MELK-0051)** — لا يَعرض شيئاً، ويأتي بعد المحتوى
            فلا يُؤخّر رسمَه. و`Suspense` شرطُ `useSearchParams` في البناء
            الساكن: بغيره يسقط `next build` على كل صفحةٍ تُولَّد مسبقاً. */}
        <Suspense fallback={null}>
          <VisitTracker />
        </Suspense>
      </body>
    </html>
  );
}
