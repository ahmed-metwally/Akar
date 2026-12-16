import { describe, expect, it } from "vitest";
import { MISSING_ATTRIBUTE, attributeOrMissing, countLabel, formatArea, formatPrice, purposeLabel } from "./display";

describe("purposeLabel", () => {
  it("يفرّق البيع عن الإيجار", () => {
    expect(purposeLabel("sale")).toBe("للبيع");
    expect(purposeLabel("rent")).toBe("للإيجار");
  });
});

describe("formatPrice", () => {
  it("يُخرج أرقاماً لاتينية بمجموعاتِ آلاف", () => {
    expect(formatPrice(1450000)).toBe("1,450,000");
  });

  it("لا يُخرج أرقاماً هندية", () => {
    expect(formatPrice(890000)).not.toMatch(/[٠-٩]/);
  });

  it("لا يُظهر كسوراً", () => {
    expect(formatPrice(1450000.7)).toBe("1,450,001");
  });
});

describe("attributeOrMissing", () => {
  it("يكتب «غير متوفر» للخاصية الغائبة", () => {
    expect(attributeOrMissing(null)).toBe(MISSING_ATTRIBUTE);
    expect(attributeOrMissing(undefined)).toBe(MISSING_ATTRIBUTE);
  });

  it("يعدّ النصّ الفارغ غياباً لا قيمة", () => {
    expect(attributeOrMissing("")).toBe(MISSING_ATTRIBUTE);
    expect(attributeOrMissing("   ")).toBe(MISSING_ATTRIBUTE);
  });

  it("يمرّر القيمة الموجودة كما هي", () => {
    expect(attributeOrMissing("نصف تشطيب")).toBe("نصف تشطيب");
  });

  it("لا يعدّ الصفر غياباً", () => {
    expect(attributeOrMissing(0)).toBe("0");
  });

  it("لا يُدوّر الخاصيةَ الرقمية — المساحةُ ليست سعراً", () => {
    expect(attributeOrMissing(120.5)).toBe("120.5");
    expect(attributeOrMissing(0.5)).toBe("0.5");
  });

  it("يُبقي مجموعاتِ الآلاف فلا تُقرأ المساحةُ بخلاف السعر على نفس البطاقة", () => {
    expect(attributeOrMissing(1200)).toBe("1,200");
  });

  it("لا يُخرج صيغةً أُسّية لرقمٍ كبير", () => {
    expect(attributeOrMissing(1e21)).not.toContain("e");
  });

  it("لا يفقد أرقاماً عشريةً بعد الثالث — افتراضُ ICU كان يُدوّرها بصمت", () => {
    expect(attributeOrMissing(120.4567)).toBe("120.4567");
    expect(attributeOrMissing(1234.56789)).toBe("1,234.56789");
  });

  it("يعرض الطابقَ السالب — البدروم طابقٌ لا غياب", () => {
    expect(attributeOrMissing(-1)).toContain("1");
    expect(attributeOrMissing(-1)).not.toBe(MISSING_ATTRIBUTE);
  });
});

describe("countLabel — تمييزُ العدد العربي", () => {
  const forms = {
    zero: "لا إعلانات",
    one: "إعلانٌ واحد",
    two: "إعلانان",
    few: "# إعلانات",
    many: "# إعلاناً",
    other: "# إعلان",
  };

  // الصيغتان الإنجليزيتان تُنتجان «2 إعلاناً» و«3 إعلاناً»، وكلاهما خطأ.
  it.each([
    [0, "لا إعلانات"],
    [1, "إعلانٌ واحد"],
    [2, "إعلانان"],
    [3, "3 إعلانات"],
    [10, "10 إعلانات"],
    [11, "11 إعلاناً"],
    [99, "99 إعلاناً"],
    [100, "100 إعلان"],
  ])("العدد %i يأخذ صيغته", (count, expected) => {
    expect(countLabel(count, forms)).toBe(expected);
  });
});

describe("formatArea", () => {
  it("يحذف الأصفار بعد الفاصلة", () => {
    expect(formatArea("160.00")).toBe("160");
    expect(formatArea("160.50")).toBe("160.5");
  });
});
