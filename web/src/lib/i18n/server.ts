import { headers } from "next/headers";
import { LOCALE_HEADER, readLocale, type Locale } from "./locale";
import { makeT, type T } from "./translate";

/** لغةُ الطلب الحاليّ كما كتبها `proxy.ts`. */
export async function getLocale(): Promise<Locale> {
  return readLocale((await headers()).get(LOCALE_HEADER));
}

/** مترجمُ مكوّنات الخادم: `const { t, locale } = await getT()`. */
export async function getT(): Promise<{ t: T; locale: Locale }> {
  const locale = await getLocale();
  return { t: makeT(locale), locale };
}
