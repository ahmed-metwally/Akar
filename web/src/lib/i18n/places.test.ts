import { describe, expect, it } from "vitest";
import { placeNamesFrom, withPlaceName, withPlaceNames } from "./places";

const areas = [
  { name_ar: "مركز أبوكبير", name_en: "Abu Kbeer" },
  { name_ar: "دهب", name_en: "Dahab" },
];

describe("places", () => {
  it("maps the listing's Arabic place, with or without the مركز/قسم prefix", () => {
    const names = placeNamesFrom(areas, "en");
    const out = withPlaceNames(
      [{ markaz: "أبوكبير" }, { markaz: "مركز أبوكبير" }, { markaz: "دهب" }, { markaz: "مجهول" }],
      names,
    );
    expect(out.map((i) => i.markaz)).toEqual(["Abu Kbeer", "Abu Kbeer", "Dahab", "مجهول"]);
  });

  it("leaves Arabic pages untouched", () => {
    const names = placeNamesFrom(areas, "ar");
    expect(names.size).toBe(0);
    expect(withPlaceName({ markaz: "دهب" }, names).markaz).toBe("دهب");
  });
});
