/**
 * القاموسُ الإنجليزيّ (MELK-0058): **المفتاحُ هو النصُّ العربيُّ كما في المكوّن
 * بالحرف**. ويُقسَّم بالمنطقة كي لا تتصادم دفعاتُ الترجمة على ملفٍّ واحد.
 */
import { CHROME } from "./en/chrome";
import { HOME } from "./en/home";
import { LISTINGS } from "./en/listings";
import { MAP } from "./en/map";
import { PAGES } from "./en/pages";

export const EN: Readonly<Record<string, string>> = {
  ...CHROME,
  ...HOME,
  ...LISTINGS,
  ...MAP,
  ...PAGES,
};
