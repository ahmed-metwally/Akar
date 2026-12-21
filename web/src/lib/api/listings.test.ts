import { describe, expect, it } from "vitest";
import { pageNumber, priceRange } from "./listings";

/**
 * ترجمةُ عنوان الصفحة إلى معامِلات العقد.
 *
 * وهي حدٌّ يدخل منه ما يكتبه إنسانٌ بيده في شريط العنوان: نطاقٌ ناقصُ طرف،
 * ونصٌّ ليس رقماً، وصفحةٌ صفر. ولم يكن عليها اختبارٌ واحد.
 */
describe("priceRange", () => {
  it("لا يُرسل معامِلاً حين لا ميزانية", () => {
    expect(priceRange(undefined)).toEqual({});
    expect(priceRange("")).toEqual({});
  });

  it("يترجم النطاقَ الكامل إلى طرفين", () => {
    expect(priceRange("500000-1000000")).toEqual({
      min_price: "500000",
      max_price: "1000000",
    });
  });

  it("والنطاقُ المفتوحُ أعلاه يُرسل حدَّه الأدنى وحده", () => {
    expect(priceRange("5000000-")).toEqual({ min_price: "5000000" });
  });

  it("والمفتوحُ أدناه يُرسل حدَّه الأعلى وحده", () => {
    expect(priceRange("-500000")).toEqual({ max_price: "500000" });
  });

  it("وما ليس رقماً لا يُرسَل أصلاً، فلا يردّه العقدُ بـ400", () => {
    expect(priceRange("abc")).toEqual({});
    expect(priceRange("abc-xyz")).toEqual({});
    expect(priceRange("abc-1000")).toEqual({ max_price: "1000" });
  });
});

describe("pageNumber", () => {
  it("الصفحةُ الأولى حين لا رقم", () => {
    expect(pageNumber(undefined)).toBe(1);
    expect(pageNumber("")).toBe(1);
  });

  it("ويقرأ الرقمَ الصحيح كما هو", () => {
    expect(pageNumber("3")).toBe(3);
  });

  it("وصفرٌ وسالبٌ وكسرٌ ونصٌّ كلُّها الصفحةُ الأولى، لا معامِلٌ يَرُدّه العقد", () => {
    for (const raw of ["0", "-2", "1.5", "abc", "٣"]) {
      expect(pageNumber(raw)).toBe(1);
    }
  });
});
