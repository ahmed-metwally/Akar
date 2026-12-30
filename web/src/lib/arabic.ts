/**
 * «الإسكندرية» و«الاسكندرية» اسمٌ واحد: الهمزاتُ والتاءُ المربوطة والياءُ
 * تُوحَّد، و«ال» في أول الكلمة تسقط — فيُطابَق ما يكتبه الباحثُ كما يكتبه.
 */
export function normalizeArabic(s: string): string {
  return s
    .trim()
    .replace(/[أإآ]/g, "ا")
    .replace(/ة/g, "ه")
    .replace(/ى/g, "ي")
    .replace(/^ال/, "")
    .replace(/\s+/g, " ");
}
