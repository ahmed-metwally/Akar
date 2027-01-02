import type { Locale } from "./locale";
import { EN } from "./dictionary";

export type Params = Record<string, string | number>;
export type T = (arabic: string, params?: Params) => string;

/**
 * **النصُّ العربيُّ هو المفتاح** (MELK-0058): يبقى مكتوباً في المكوّن كما هو،
 * والقاموسُ الإنجليزيُّ يقابله. فلا مفتاحَ مُخترَعٌ يُبحث عنه، ولا نصَّ عربيَّ
 * يضيع خلف اسمٍ رمزيّ. وما لا ترجمةَ له يُعرض عربياً — ويحرسه اختبارُ القاموس.
 *
 * و`{n}` في النصّ يُملأ من `params` في اللغتين.
 */
export function translate(locale: Locale, arabic: string, params?: Params): string {
  const text = locale === "en" ? (EN[arabic] ?? arabic) : arabic;
  if (!params) return text;
  return text.replace(/\{(\w+)\}/g, (whole, key: string) =>
    key in params ? String(params[key]) : whole,
  );
}

export function makeT(locale: Locale): T {
  return (arabic, params) => translate(locale, arabic, params);
}
