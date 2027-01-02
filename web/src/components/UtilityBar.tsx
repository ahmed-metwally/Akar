"use client";

import { useT } from "@/lib/i18n/client";
import { ClockIcon, MailIcon, PhoneIcon } from "./icons";
import { LangSwitch } from "./LangSwitch";
import { SocialRow } from "./SocialRow";
import { ThemeToggle } from "./ThemeToggle";

/** الشريطُ العلويُّ الرفيع — **بنفسجيٌّ عميقٌ بنصٍّ أبيضَ وأيقوناتٍ ذهبية**.
 *
 *  مبنيٌّ على نموذج مالك المنتج (٢٤ ديسمبر ٢٠٢٦). وكان ذهبياً بنصٍّ كحليّ
 *  على الهوية السابقة.
 *
 *  **والذهبيُّ هنا لمسةٌ لا فعل**: يُلوّن أيقونتَي البريد والهاتف وقرصَ «ع»،
 *  ولا يحمل رابطاً ولا زرّاً — فلا ينازع البنفسجيَّ على دلالة الفعل.
 *
 *  **وأيقوناتُ التواصل حاضرةٌ بروابطَ فارغة** (قرارُ مالك المنتج): تُرى ولا
 *  تُنقر حتى تُفتح الحسابات — انظر `SocialRow`.
 */
export function UtilityBar() {
  const { t } = useT();
  return (
    <div className="w-full bg-brand-deep text-on-dark">
      <div className="mx-auto flex max-w-[1560px] flex-wrap items-center justify-between gap-x-5 gap-y-1 px-5 py-2 text-micro">
        {/* البريدُ والهاتف — أولُ ما يُقرأ في RTL، وهو طرفُ اليمين. */}
        <div className="flex items-center gap-4">
          <a
            href="mailto:hello@melk.eg"
            className="flex items-center gap-2 text-on-dark hover:underline"
          >
            <span className="text-amber" aria-hidden="true"><MailIcon size={15} /></span>
            hello@melk.eg
          </a>
          <Bar />
          <a
            href="tel:+2025551234"
            dir="ltr"
            className="flex items-center gap-2 tabular-nums text-on-dark hover:underline"
          >
            <span className="text-amber" aria-hidden="true"><PhoneIcon size={15} /></span>
            +20 2 5551234
          </a>
        </div>

        <div className="flex items-center gap-4">
          <span className="hidden items-center gap-2 lg:flex">
            <span className="text-amber" aria-hidden="true"><ClockIcon size={15} /></span>
            {t("الإثنين — السبت : 9 ص إلى 5 م")}
          </span>
          <span className="hidden lg:block"><Bar /></span>
          <ThemeToggle />
          <LangSwitch />
          <Bar />
          {/* **تسقط على الهاتف**: رموزُ التواصل تدفع الشريطَ إلى صفٍّ ثانٍ
              فيأكل 110 بكسلاً من شاشةٍ طولُها 812 قبل أن يبدأ المحتوى. */}
          <span className="hidden sm:inline-flex"><SocialRow /></span>
        </div>
      </div>
    </div>
  );
}

/** فاصلٌ رأسيٌّ خفيف. شفافيةٌ لا لونٌ ثابت: يتبع الأرضيةَ أيّاً كانت. */
function Bar() {
  return <span className="h-3.5 w-px bg-on-dark/30" aria-hidden="true" />;
}
