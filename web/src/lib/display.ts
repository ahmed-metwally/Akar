// منطقُ العرض الخالص: لا شبكة ولا حالة، فيُختبر وحده.
import type { Locale } from "./i18n/locale";
import { translate } from "./i18n/translate";

/** الغرضُ مفتاحٌ لا حقلٌ كبقية الحقول (§ت-11): المشتري والمستأجر شخصان مختلفان. */
export type Purpose = "sale" | "rent";

export function purposeLabel(purpose: Purpose): string {
  return purpose === "sale" ? "للبيع" : "للإيجار";
}

/** الغرضان عنوانان اثنان لا أكثر: أيُّ قيمةٍ أخرى تُقرأ بيعاً. */
export function readPurpose(value: string | string[] | undefined): Purpose {
  return value === "rent" ? "rent" : "sale";
}

/**
 * السعرُ بأرقامٍ لاتينية ومجموعاتِ آلاف، على نسق الأنظمة الإدارية.
 * و`ar-EG` وحدها تُخرج أرقاماً هندية، فيُثبَّت نظامُ الأرقام صراحةً.
 */
export function formatPrice(amount: number): string {
  return new Intl.NumberFormat("ar-EG-u-nu-latn", {
    maximumFractionDigits: 0,
  }).format(amount);
}

/**
 * الاكتمالُ يُعرض ولا يُرتِّب (MELK-0016): الخاصيةُ الغائبة تُكتب «غير متوفر»
 * صريحةً، ولا يُخصم بها من أي ترتيب.
 */
export const MISSING_ATTRIBUTE = "غير متوفر";

export function attributeOrMissing(
  value: string | number | null | undefined,
): string {
  if (value === null || value === undefined) return MISSING_ATTRIBUTE;
  // والرقمُ هنا خاصيةٌ لا سعر: غرفٌ وحمّاماتٌ وطابقٌ ومساحة. فلا يُدوَّر كما
  // يُدوَّر السعر (120.5 م² ليست 121)، ولا يُترك بلا مجموعاتِ آلاف فتُقرأ مساحةٌ
  // من أربعة أرقام بخلاف السعر على نفس البطاقة.
  //
  // والسقفُ مرفوعٌ صراحةً: افتراضُ ICU ثلاثةُ أرقامٍ عشرية، فمساحةٌ من أربعة تُدوَّر
  // بصمت — وهو نفسُ الفقدان الذي رُفع التدويرُ لأجله.
  if (typeof value === "number") {
    return new Intl.NumberFormat("ar-EG-u-nu-latn", {
      maximumFractionDigits: 20,
    }).format(value);
  }
  const trimmed = value.trim();
  return trimmed === "" ? MISSING_ATTRIBUTE : trimmed;
}

/**
 * تمييزُ العدد في العربية — ستُّ صيغٍ لا صيغتان.
 *
 * «2 إعلاناً» و«3 إعلاناً» كلاهما خطأ: الاثنان مثنّى، والثلاثةُ إلى العشرة
 * جمعٌ مجرور، وما فوقها إلى التسعة والتسعين مفردٌ منصوب. والإنجليزيةُ صيغتان
 * فيُكتب الكودُ عليهما بالعادة، فيخرج نصٌّ يقرؤه المصريُّ ترجمةً آلية.
 *
 * و`Intl.PluralRules` العربية تُعطي الفئاتِ الستّ، فالقاعدةُ من المنصة لا من
 * `if` مكتوبةٍ بيد تنسى 11 و100.
 */
const ARABIC_PLURAL = new Intl.PluralRules("ar-EG");

export type CountForms = {
  zero: string;
  one: string;
  two: string;
  few: string;
  many: string;
  other: string;
};

export function countLabel(count: number, forms: CountForms, locale: Locale = "ar"): string {
  const digits = new Intl.NumberFormat("ar-EG-u-nu-latn").format(count);
  if (locale === "en") {
    // **والإنجليزيةُ صيغتان لا ست** (MELK-0058): المفردُ من `one` والجمعُ من `other`،
    // وترجمتاهما في القاموس؛ و`zero` تبقى إن كانت عبارةً («لا إعلانات»).
    const form = count === 0 ? forms.zero : count === 1 ? forms.one : forms.other;
    return translate("en", form).replace("#", digits);
  }
  return forms[ARABIC_PLURAL.select(count) as keyof CountForms].replace("#", digits);
}

/** مساحةٌ بلا أصفارٍ بعد الفاصلة: «160 م²» لا «160.00 م²». */
export function formatArea(value: number | string): string {
  const amount = Number(value);
  if (!Number.isFinite(amount)) return String(value);
  return new Intl.NumberFormat("ar-EG-u-nu-latn", {
    maximumFractionDigits: 2,
  }).format(amount);
}

/** رمزُ وحدة المساحة. «م²» للمتر المربّع، و«ط» للقيراط ونحوه.
 *
 *  **الوحدةُ تُكتب مع الرقم لا في عنوان العمود**: عمودٌ من أرقامٍ عاريةٍ لا
 *  يُعرف جنسُها عند المسح السريع، والمقارنةُ هي كلُّ عمل هذه الشبكة.
 */
export function unitLabel(unit: string): string {
  const MAP: Record<string, string> = {
    sqm: "م²",
    feddan: "فدان",
    qirat: "قيراط",
  };
  return MAP[unit] ?? unit;
}

/**
 * السعرُ مختصراً لفقاعة الدبّوس: «1.4 مليون» · «45 ألف» (تذكرة 281).
 *
 * **والخريطةُ تُقرأ بالمسح لا بالقراءة**: «985,000 جنيه» على كلِّ دبوسٍ يجعل
 * الفقاعاتِ أعرضَ من المسافات بينها، فتتراكب في كلِّ حيٍّ فيه أكثرُ من إعلانين.
 * والرقمُ الكاملُ في البطاقة المختصرة عند النقر، فلا يضيع شيء.
 *
 * **ومنزلةٌ عشريةٌ واحدةٌ تُحذف إن كانت صفراً**: «2 مليون» لا «2.0 مليون».
 */
export function compactPrice(amount: number, locale: Locale = "ar"): string {
  if (!Number.isFinite(amount) || amount <= 0) return formatPrice(amount);
  const one = (n: number) => String(Math.round(n * 10) / 10);
  if (amount >= 1_000_000) return `${one(amount / 1_000_000)}${locale === "en" ? "M" : " مليون"}`;
  if (amount >= 1_000) return `${one(amount / 1_000)}${locale === "en" ? "K" : " ألف"}`;
  return formatPrice(amount);
}
