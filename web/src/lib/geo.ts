/**
 * أيُّ منطقةٍ تحوي النقطة — لعدِّ إعلانات كلِّ محافظةٍ ومركزٍ على الخريطة (تذكرة 281).
 *
 * **ولمَ نعدُّ هنا لا نسأل `/areas/with-listings`؟** ذاك العدُّ لا يعرف الغرضَ
 * ولا النوع: يقول «الشرقية ٤٠» والباحثُ على «فيلا للإيجار» يجد فيها ثلاثاً.
 * والإعلاناتُ نفسُها قد جُلبت لترتسم دبابيسَ، فعدُّها بمواضعها يُطابق ما يراه
 * الباحثُ حين يفتح المنطقة.
 *
 * **والحلقاتُ مسطَّحة** (المضلّعُ المتعدّدُ وثقوبُه حلقاتٌ متتالية، كما في
 * `AreaShape.rings`)، فقاعدةُ الزوجي/الفردي تكفي: نقطةٌ في ثقبٍ تقطع حدَّين.
 */
export type Ring = readonly (readonly [number, number])[];

export function containsPoint(rings: readonly Ring[], lon: number, lat: number): boolean {
  let inside = false;
  for (const ring of rings) {
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const [xi, yi] = ring[i]!;
      const [xj, yj] = ring[j]!;
      if (yi > lat !== yj > lat && lon < ((xj - xi) * (lat - yi)) / (yj - yi) + xi) {
        inside = !inside;
      }
    }
  }
  return inside;
}

/** عددُ النقاط في كلِّ منطقة. النقطةُ تُعَدّ لأول منطقةٍ تحويها وحدَها. */
export function countByRegion(
  regions: readonly { id: string; rings: readonly Ring[] }[],
  points: readonly { lat: number; lon: number }[],
): Record<string, number> {
  const counts: Record<string, number> = Object.fromEntries(regions.map((r) => [r.id, 0]));
  for (const p of points) {
    const hit = regions.find((r) => containsPoint(r.rings, p.lon, p.lat));
    if (hit) counts[hit.id]! += 1;
  }
  return counts;
}
