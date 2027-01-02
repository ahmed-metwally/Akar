"use client";

import { usePathname } from "next/navigation";
import { useT } from "@/lib/i18n/client";
import { switchHref, type Locale } from "@/lib/i18n/locale";

/** مُبدِّلُ اللغة (MELK-0058): «ع» للعربية و«EN» للإنجليزية، والصفحةُ نفسُها.
 *
 *  **والرابطُ رابطٌ حقيقيّ** يعمل بلا جافاسكربت ويُفهرَس؛ والنقرةُ تحمل معها
 *  ما في العنوان من بحثٍ وفلاتر فلا يفقد الباحثُ نتائجه بتبديل اللغة.
 */
export function LangSwitch() {
  const { t, locale } = useT();
  const path = usePathname() || "/";
  const item = (to: Locale, label: string, name: string) => {
    const on = locale === to;
    return (
      <a
        href={switchHref(path, to)}
        hrefLang={to}
        lang={to}
        aria-current={on ? "true" : undefined}
        aria-label={name}
        onClick={(event) => {
          if (on) return event.preventDefault();
          event.preventDefault();
          const { pathname, search } = window.location;
          window.location.assign(switchHref(pathname + search, to));
        }}
        className={
          on
            ? "rounded-full bg-amber px-2 py-0.5 text-brand-deep hover:no-underline"
            : "rounded-full px-2 py-0.5 text-on-dark/80 hover:text-on-dark hover:no-underline"
        }
      >
        {label}
      </a>
    );
  };
  return (
    <div className="flex items-center gap-1 text-micro font-semibold" role="group" aria-label={t("لغة الواجهة")}>
      {item("ar", "ع", "العربية")}
      {item("en", "EN", "English")}
    </div>
  );
}
