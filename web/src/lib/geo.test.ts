import { describe, expect, it } from "vitest";
import { containsPoint, countByRegion } from "./geo";

// مربّعٌ ٠–١٠ بثقبٍ ٤–٦: الحلقاتُ مسطَّحةٌ كما تصل من `/areas/shapes`.
const square: [number, number][] = [[0, 0], [10, 0], [10, 10], [0, 10], [0, 0]];
const hole: [number, number][] = [[4, 4], [6, 4], [6, 6], [4, 6], [4, 4]];

describe("containsPoint", () => {
  it("داخلُ المضلّع وخارجُه", () => {
    expect(containsPoint([square], 2, 2)).toBe(true);
    expect(containsPoint([square], 12, 2)).toBe(false);
  });
  it("نقطةٌ في الثقب ليست في المنطقة", () => {
    expect(containsPoint([square, hole], 5, 5)).toBe(false);
    expect(containsPoint([square, hole], 2, 5)).toBe(true);
  });
});

describe("countByRegion", () => {
  it("يعدّ كلَّ نقطةٍ لمنطقتها، والخارجةُ لا تُعَدّ", () => {
    const east: [number, number][] = [[10, 0], [20, 0], [20, 10], [10, 10], [10, 0]];
    const counts = countByRegion(
      [{ id: "w", rings: [square] }, { id: "e", rings: [east] }],
      [{ lon: 1, lat: 1 }, { lon: 15, lat: 5 }, { lon: 16, lat: 6 }, { lon: 50, lat: 5 }],
    );
    expect(counts).toEqual({ w: 1, e: 2 });
  });
});
