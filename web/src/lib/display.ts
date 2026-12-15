// منطقُ العرض الخالص: لا شبكة ولا حالة، فيُختبر وحده.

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
