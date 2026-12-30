import { describe, expect, it } from "vitest";
import { safeNext } from "./safe-next";
import { compactPrice } from "./display";
import { formatView, parseView } from "./map-view";

describe("safeNext — العودةُ بعد الدخول إلى مسارٍ داخليٍّ وحدَه", () => {
  it("يقبل المسارَ الداخليَّ بوسائطه", () => {
    expect(safeNext("/map?listing=abc&v=30.1,31.2,14")).toBe("/map?listing=abc&v=30.1,31.2,14");
    expect(safeNext("/listings/abc")).toBe("/listings/abc");
  });

  it.each([
    ["عنوانٌ كامل", "https://evil.example/login"],
    ["بلا مخطَّط", "//evil.example"],
    ["شرطةٌ مائلةٌ عكسية", "/\\evil.example"],
    ["مخطَّطُ جافاسكربت", "javascript:alert(1)"],
    ["محرفُ تحكّم", "/map\n//evil.example"],
    ["فارغ", ""],
    ["غائب", null],
  ])("يرفض %s", (_label, raw) => {
    expect(safeNext(raw)).toBeNull();
  });
});

describe("compactPrice — السعرُ مختصراً على الدبّوس", () => {
  it.each([
    [1_440_000, "1.4 مليون"],
    [2_000_000, "2 مليون"],
    [23_900_000, "23.9 مليون"],
    [45_000, "45 ألف"],
    [87_500, "87.5 ألف"],
    [950_000, "950 ألف"],
  ])("%d ← %s", (amount, label) => {
    expect(compactPrice(amount)).toBe(label);
  });
});

describe("parseView — موضعُ الخريطة من الرابط", () => {
  it("يقرأ موضعاً في مصر ويعيده كما كُتب", () => {
    const v = parseView("30.59,31.5,9");
    expect(v).toEqual({ lat: 30.59, lng: 31.5, zoom: 9 });
    expect(formatView({ lat: 30.59, lng: 31.5 }, 9)).toBe("30.59000,31.50000,9");
  });

  it.each([
    ["خارج مصر", "51.5,-0.12,10"],
    ["تكبيرٌ خارج النطاق", "30.5,31.5,40"],
    ["نصٌّ لا أرقام", "abc"],
    ["ناقص", "30.5,31.5"],
    ["غائب", undefined],
  ])("يرفض %s", (_label, raw) => {
    expect(parseView(raw)).toBeNull();
  });
});
