import { fetchAreaChildren } from "@/lib/api/areas";
import type { Locale } from "./locale";

/**
 * **اسمُ المكان على الإعلان نصٌّ عربيّ** (`markaz`)، والعقدُ لا يحمل معرّفَ العقدة
 * مع الإعلان. فالإنجليزيُّ يُستخرج من شجرة المناطق بالاسم (MELK-0058): «مركز أبوكبير»
 * في الشجرة هو «أبوكبير» على الإعلان، فتسقط البادئةُ ثم يُطابَق.
 * طابق الـ358 اسماً على الإعلانات المحلية كلُّها عند كتابته.
 */
const PREFIX = /^(مركز|قسم) /;

type Area = { name_ar: string; name_en: string };

/** من مراكزَ جُلبت أصلاً (الرئيسية والخريطة تجلبانها لغرضٍ آخر). */
export function placeNamesFrom(areas: readonly Area[], locale: Locale): Map<string, string> {
  const names = new Map<string, string>();
  if (locale !== "en") return names;
  for (const area of areas) {
    if (!area.name_en) continue;
    for (const key of [area.name_ar, area.name_ar.replace(PREFIX, "")]) {
      if (!names.has(key)) names.set(key, area.name_en);
    }
  }
  return names;
}

/** يجلب المراكزَ بنفسه — للصفحات التي لا تجلبها. والعربيةُ لا تنادي البوّابة. */
export async function placeNames(locale: Locale): Promise<Map<string, string>> {
  if (locale !== "en") return new Map();
  return placeNamesFrom(await fetchAreaChildren(undefined, "2"), locale);
}

/** نسخةٌ من الإعلانات باسم المكان الإنجليزيّ حيث عُرف، والباقي كما هو. */
export function withPlaceNames<T extends { markaz: string }>(
  items: readonly T[],
  names: ReadonlyMap<string, string>,
): T[] {
  if (names.size === 0) return [...items];
  return items.map((item) => ({ ...item, markaz: names.get(item.markaz) ?? item.markaz }));
}

/** إعلانٌ واحد — صفحةُ التفاصيل. */
export function withPlaceName<T extends { markaz: string }>(item: T, names: ReadonlyMap<string, string>): T {
  const markaz = names.get(item.markaz);
  return markaz ? { ...item, markaz } : item;
}
