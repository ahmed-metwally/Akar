/** لغتا الواجهة (MELK-0058). العربيةُ الأصلُ بلا بادئة، والإنجليزيةُ تحت `/en`. */
export type Locale = "ar" | "en";

/** الترويسةُ التي يكتبها `proxy.ts` لكلِّ طلب. */
export const LOCALE_HEADER = "x-melk-locale";

export function readLocale(value: string | null | undefined): Locale {
  return value === "en" ? "en" : "ar";
}

export function dirOf(locale: Locale): "rtl" | "ltr" {
  return locale === "en" ? "ltr" : "rtl";
}

/**
 * الرابطُ الداخليُّ في لغة الصفحة: `/map` يبقى في العربية ويصير `/en/map` في
 * الإنجليزية. والروابطُ الخارجيةُ و`#` و`mailto:` و`tel:` لا تُمسّ.
 */
export function localHref(locale: Locale, href: string): string {
  if (locale === "ar" || !href.startsWith("/") || href.startsWith("//")) return href;
  if (href.startsWith("/api/") || href === "/en" || href.startsWith("/en/")) return href;
  return href === "/" ? "/en" : `/en${href}`;
}

/** المسارُ نفسُه في اللغة الأخرى — لمُبدِّل اللغة. */
export function switchHref(pathAndQuery: string, to: Locale): string {
  const bare = pathAndQuery === "/en" ? "/" : pathAndQuery.replace(/^\/en(?=[/?]|$)/, "") || "/";
  return localHref(to, bare);
}
