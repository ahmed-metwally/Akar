import { describe, expect, it } from "vitest";
import { PROPERTY_TYPES } from "@/lib/search-filters";
import { finishingLabel } from "@/lib/listing-view";
import { FACT_SHAPES, TYPE_SHAPES, factIconMarkup } from "./type-icons";

describe("أيقوناتُ الأقسام (تذكرة 286)", () => {
  // قسمٌ يُضاف إلى المعجم بلا أيقونةٍ يُرسم بيتاً صامتاً — وهذا الفحصُ يمنعه.
  it("لكلِّ قسمٍ في المعجم أيقونتُه، ولا أيقونةَ لقسمٍ غيرِ موجود", () => {
    expect(Object.keys(TYPE_SHAPES).sort()).toEqual(PROPERTY_TYPES.map((t) => t.value).sort());
  });

  it("نصُّ نافذة الخريطة SVG ثابتٌ بلا قيمةٍ من خارج", () => {
    const markup = factIconMarkup("bedroom");
    expect(markup.startsWith("<svg")).toBe(true);
    expect(markup.match(/<path /g)).toHaveLength(FACT_SHAPES.bedroom.length);
  });
});

describe("finishingLabel", () => {
  it("يُعرِّب قيمةَ المعجم، ويُبقي المجهولةَ كما هي، والغائبةُ null", () => {
    expect(finishingLabel("finished")).toBe("تشطيب كامل");
    expect(finishingLabel("luxury")).toBe("luxury");
    expect(finishingLabel(null)).toBeNull();
  });
});
