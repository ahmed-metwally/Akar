import type { Metadata, Viewport } from "next";
import { Suspense } from "react";

import VisitTracker from "@/components/VisitTracker";

// **الخطّان مستضافان ذاتياً من حزم npm** (fontsource، برخصة SIL OFL): لا نداءَ
// لطرفٍ ثالث وقتَ العرض ولا اعتمادَ على الشبكة وقتَ البناء.
// Poppins للّاتيني والأرقام، وReadex Pro للعربي — وهو الأقربُ إلى طباعة المرجع
// الذي اختاره مالكُ المنتج (تذكرة 300): حروفٌ عريضةٌ مستديرةٌ هادئةُ التباين.
import "@fontsource/poppins/400.css";
import "@fontsource/poppins/500.css";
import "@fontsource/poppins/600.css";
import "@fontsource/poppins/700.css";
import "@fontsource/readex-pro/300.css";
import "@fontsource/readex-pro/400.css";
import "@fontsource/readex-pro/500.css";
import "@fontsource/readex-pro/600.css";
import "@fontsource/readex-pro/700.css";
import "./globals.css";
import { LocaleProvider } from "@/lib/i18n/client";
import { dirOf } from "@/lib/i18n/locale";
import { getLocale, getT } from "@/lib/i18n/server";

// عربيٌّ من اليمين لليسار أصلاً لا إضافةً لاحقة (تذكرة 03).
// والإنجليزيةُ تحت `/en` بنفس الصفحات (MELK-0058): اللغةُ والاتجاهُ من الطلب.
export async function generateMetadata(): Promise<Metadata> {
  const { t } = await getT();
  return {
    title: t("مِلْك — العقار من صاحبه إلى صاحبه"),
    description: t(
      "عقارات معروضة من ملاكها مباشرة في محافظات مصر، بإثبات ملكية مراجع، والتواصل داخل المنصة.",
    ),
  };
}

export const viewport: Viewport = { width: "device-width", initialScale: 1 };

export default async function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const locale = await getLocale();
  return (
    <html lang={locale} dir={dirOf(locale)} suppressHydrationWarning>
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
        <LocaleProvider locale={locale}>{children}</LocaleProvider>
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
