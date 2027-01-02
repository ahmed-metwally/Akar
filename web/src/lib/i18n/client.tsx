"use client";

import { createContext, useContext, useMemo, type ReactNode } from "react";
import { localHref, type Locale } from "./locale";
import { makeT, type T } from "./translate";

const LocaleContext = createContext<Locale>("ar");

/** يحمل لغةَ الطلب إلى مكوّنات العميل — يضعه التخطيطُ الجذريّ مرةً واحدة. */
export function LocaleProvider({ locale, children }: { locale: Locale; children: ReactNode }) {
  return <LocaleContext.Provider value={locale}>{children}</LocaleContext.Provider>;
}

/** مترجمُ مكوّنات العميل: `const { t, locale, href } = useT()`. */
export function useT(): { t: T; locale: Locale; href: (path: string) => string } {
  const locale = useContext(LocaleContext);
  return useMemo(
    () => ({ t: makeT(locale), locale, href: (path: string) => localHref(locale, path) }),
    [locale],
  );
}
