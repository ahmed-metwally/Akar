/**
 * أيقونةٌ لكلِّ قسمٍ عقاريّ (MELK-0057) ولكلِّ خاصية — تذكرة 286.
 *
 * **مسارٌ واحدٌ يُرسم مرتين**: عنصرَ React في الصفحات، ونصَّ SVG في نافذة ليفليت
 * (تُبنى عقدةً خارج React). فالأيقونةُ لا تُكتب نسختين تفترقان يوماً.
 *
 * وعلى أسلوب `icons.tsx`: خطٌّ بلون النصّ على شبكة 24، بلا تعبئة ولا طلبِ شبكة.
 */

type Shape = readonly string[];

/** الأقسامُ العشرون. المفتاحُ قيمةُ `property_type`. */
export const TYPE_SHAPES: Record<string, Shape> = {
  // شقة: عمارةٌ بنافذةٍ واحدةٍ مُبرَزة — الوحدةُ داخل المبنى.
  apartment: ["M5 21V4h14v17", "M3 21h18", "M9 8h2M13 8h2M9 12h2M13 12h2", "M10 21v-4h4v4"],
  // فيلا: سقفان وطابقان.
  villa: ["M2 12l6-5 6 5", "M12 10.5L17 7l5 4", "M4 11v10h16V10", "M9 21v-5h4v5", "M16 14h2"],
  // بيت: سقفٌ وبابٌ ونافذة.
  house: ["M3 11l9-7 9 7", "M5 9.5V21h14V9.5", "M10 21v-6h4v6"],
  // عمارة: برجٌ بشبكة نوافذ.
  building: ["M6 21V3h12v18", "M3 21h18", "M9 6h2M13 6h2M9 9.5h2M13 9.5h2M9 13h2M13 13h2", "M10.5 21v-4h3v4"],
  // أرض بناء: قطعةٌ محدَّدةٌ بأوتادها وعليها علم.
  building_land: ["M3 19l4-9h10l4 9z", "M12 10V3l4 1.5L12 6", "M8 15h8"],
  // أرض زراعية: سطورُ حقلٍ وبرعم.
  farm_land: ["M3 20c3-2 6-2 9 0s6 2 9 0", "M3 16c3-2 6-2 9 0s6 2 9 0", "M12 13V7", "M12 9c0-2.5 2-4 4.5-4 0 2.5-2 4-4.5 4z", "M12 10c0-2-1.6-3.2-3.6-3.2 0 2 1.6 3.2 3.6 3.2z"],
  // محل: واجهةٌ بمظلّة.
  shop: ["M4 10v11h16V10", "M3 6l2-3h14l2 3v2a2.5 2.5 0 0 1-4.5 1.5 2.5 2.5 0 0 1-4.5 0 2.5 2.5 0 0 1-4.5 0A2.5 2.5 0 0 1 3 8z", "M9 21v-6h6v6"],
  // صيدلية: صليبٌ داخل لافتة.
  pharmacy: ["M5 3h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z", "M10 7h4v3h3v4h-3v3h-4v-3H7v-4h3z"],
  // مكتب إداري: حقيبة.
  office: ["M3 8h18v12H3z", "M9 8V5h6v3", "M3 13h18", "M11 13v2h2v-2"],
  // استوديو: غرفةٌ واحدةٌ فيها سريرٌ وباب.
  studio: ["M4 21V5h16v16", "M2 21h20", "M7 16v-3h6v3", "M7 16h6", "M16 21v-6h2.5v6"],
  // غرفة: بابٌ مفتوح.
  room: ["M5 21V4h9v17", "M14 5l5 1.5V21", "M3 21h18", "M11 12.5v1"],
  // استراحة: نخلةٌ ومظلّة.
  rest_house: ["M12 21V10", "M12 10C9 7 6 7.5 4 9", "M12 10c3-3 6-2.5 8-1", "M12 10C11 6.5 8.5 5 6 5", "M12 10c1-3.5 3.5-5 6-5", "M7 21h10"],
  // كشك: كوخٌ صغيرٌ بنافذة بيع.
  kiosk: ["M6 21V9h12v12", "M4 9l2-5h12l2 5z", "M9 13h6v3H9z", "M4 21h16"],
  // مستودع: سقفٌ عريضٌ وبابٌ مُدرَّج.
  warehouse: ["M2 9l10-5 10 5v12", "M2 21V9", "M7 21v-9h10v9", "M7 15h10M7 18h10", "M1 21h22"],
  // مجمع: ثلاثةُ بيوت.
  compound: ["M2 13l3.5-3 3.5 3v8H2z", "M15 13l3.5-3 3.5 3v8h-7z", "M8.5 9L12 6l3.5 3v12h-7z", "M1 21h22"],
  // ورشة: مطرقةٌ على سندان.
  workshop: ["M12 3l5 5-2.5 2.5-5-5z", "M14.5 3.5L17 1", "M12.2 9.8L4.5 17.5a1.6 1.6 0 0 0 2.3 2.3l7.7-7.7", "M14 21h8v-3h-8z", "M15.5 18v-2h5v2"],
  // مزرعة: حظيرةٌ بسقفها المنكسر.
  farm: ["M3 21V11l4-5h10l4 5v10", "M3 11h18", "M9 21v-6h6v6", "M9 15l6 6M15 15l-6 6", "M10 9h4"],
  // مصنع: صالاتٌ مسنّنةٌ ومدخنة.
  factory: ["M3 21V11l5 3v-3l5 3v-3l5 3V4h3v17z", "M2 21h20", "M7 17h2M11 17h2M15 17h2"],
  // محطة: مضخّةُ وقود.
  station: ["M5 21V5a2 2 0 0 1 2-2h6a2 2 0 0 1 2 2v16", "M3 21h14", "M7 7h6v4H7z", "M15 9h2l2 2v6a1.5 1.5 0 0 0 3 0v-7l-3-3"],
  // برج: نحيلٌ عالٍ بقمّة.
  tower: ["M9 21V6l3-3 3 3v15", "M6 21h12", "M11 8h2M11 11h2M11 14h2M11 17h2"],
};

/** الخصائص. */
export const FACT_SHAPES = {
  // غرفة نوم: سريرٌ بوسادة.
  bedroom: ["M3 19V7", "M3 15h18v4", "M21 15v-3a2 2 0 0 0-2-2h-8v5", "M5.5 12.5a1.8 1.8 0 1 0 3.6 0 1.8 1.8 0 1 0-3.6 0"],
  // صالة / غرفة معيشة: أريكة.
  living: ["M5 11V8a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v3", "M3 13a2 2 0 0 1 4 0v2h10v-2a2 2 0 0 1 4 0v4H3z", "M5 17v2M19 17v2"],
  // حمّام: حوض.
  bathroom: ["M3 12h18v2a5 5 0 0 1-5 5H8a5 5 0 0 1-5-5z", "M6 12V5.5A2.5 2.5 0 0 1 8.5 3c1.2 0 2 .8 2.3 1.8", "M7 19l-1 2M17 19l1 2"],
  // مساحة: سهمان قطريّان.
  area: ["M4 9V4h5", "M20 15v5h-5", "M4 4l6 6", "M20 20l-6-6"],
  // الدور: درج.
  floor: ["M3 20h4v-4h4v-4h4V8h4V4h2", "M3 20h18"],
  // التشطيب: بكرةُ دهان.
  finishing: ["M4 4h13v5H4z", "M17 6.5h3v5h-8v3", "M10.5 14.5h3V21h-3z"],
} as const;

export type Fact = keyof typeof FACT_SHAPES;

const attrs = (size: number) => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 1.7,
  strokeLinecap: "round" as const,
  strokeLinejoin: "round" as const,
  "aria-hidden": true as const,
});

function Draw({ shape, size }: { shape: Shape; size: number }) {
  return (
    <svg {...attrs(size)} className="melk-icon">
      {shape.map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

/** أيقونةُ القسم. قسمٌ لا أيقونةَ له يُرسم بيتاً لا فراغاً. */
export function TypeIcon({ type, size = 18 }: { type: string; size?: number }) {
  return <Draw shape={TYPE_SHAPES[type] ?? TYPE_SHAPES.house!} size={size} />;
}

export function FactIcon({ fact, size = 16 }: { fact: Fact; size?: number }) {
  return <Draw shape={FACT_SHAPES[fact]} size={size} />;
}

/** النصُّ نفسُه لنافذة ليفليت. المساراتُ ثابتةٌ هنا، فلا مدخلَ من بياناتِ مستخدم. */
export function factIconMarkup(fact: Fact, size = 14) {
  const paths = FACT_SHAPES[fact].map((d) => `<path d="${d}"/>`).join("");
  return (
    `<svg width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor"` +
    ` stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`
  );
}
