import { describe, expect, it } from "vitest";
import { normalizeArabic } from "./arabic";

describe("normalizeArabic", () => {
  it("«ابو كبير» و«أبوكبير» اسمٌ واحد — الهمزةُ والمسافةُ لا تفرّقان (تذكرة 296)", () => {
    expect(normalizeArabic("ابو كبير")).toBe(normalizeArabic("أبوكبير"));
    expect(normalizeArabic("مركز أبوكبير")).toContain(normalizeArabic("ابو كبير"));
  });

  it("والتاءُ المربوطةُ و«ال» أولَ الكلمة لا تفرّقان", () => {
    expect(normalizeArabic("الشرقية")).toBe(normalizeArabic("شرقيه"));
  });
});
