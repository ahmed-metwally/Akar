/**
 * أيقونةٌ لكلِّ قسمٍ عقاريّ (MELK-0057) ولكلِّ خاصية — تذكرة 286.
 *
 * **مسارٌ واحدٌ يُرسم مرتين**: عنصرَ React في الصفحات، ونصَّ SVG في نافذة ليفليت
 * (تُبنى عقدةً خارج React). فالأيقونةُ لا تُكتب نسختين تفترقان يوماً.
 *
 * وعلى أسلوب `icons.tsx`: خطٌّ بلون النصّ على شبكة 24، بلا تعبئة ولا طلبِ شبكة.
 *
 * ═══ ومساراتُها من Tabler Icons لا مرسومةٌ هنا (تذكرة 288) ═══
 *
 * رسمتُها أولاً بيدي، فقال مالكُ المنتج: «غير معبّرة». فالمساراتُ الآن منسوخةٌ من
 * Tabler Icons 3.64.0 (مستودعُها `tabler/tabler-icons`): مجموعةٌ مألوفةُ
 * الأشكال، وتُقرأ بلمحة. **نسخُ مسارات، لا حزمةٌ في المشروع**: لا تبعيةَ تُحدَّث ولا
 * حزمةَ أيقوناتٍ كاملةً في المتصفّح لعشرين شكلاً.
 *
 * الترخيص MIT — Copyright (c) 2020-2026 Paweł Kuna. ونصُّه كاملاً في `web/THIRD_PARTY_NOTICES.md`.
 * **ولا رابطَ هنا**: `check-single-gateway.sh` يمنع كلَّ عنوانٍ مطلقٍ في `src`، وفي
 * التعليق كذلك — والرابطُ في ملفّ الترخيص.
 */

type Shape = readonly string[];

/** الأقسامُ العشرون. المفتاحُ قيمةُ `property_type`. */
export const TYPE_SHAPES: Record<string, Shape> = {
  // شقة: مبنى سكنيّ — tabler `building`.
  apartment: ["M3 21l18 0", "M9 8l1 0", "M9 12l1 0", "M9 16l1 0", "M14 8l1 0", "M14 12l1 0", "M14 16l1 0", "M5 21v-16a2 2 0 0 1 2 -2h10a2 2 0 0 1 2 2v16"],
  // فيلا: بيتٌ وحديقة — tabler `building-estate`.
  villa: ["M3 21h18", "M19 21v-4", "M19 17a2 2 0 0 0 2 -2v-2a2 2 0 1 0 -4 0v2a2 2 0 0 0 2 2", "M14 21v-14a3 3 0 0 0 -3 -3h-4a3 3 0 0 0 -3 3v14", "M9 17v4", "M8 13h2", "M8 9h2"],
  // بيت — tabler `home`.
  house: ["M5 12l-2 0l9 -9l9 9l-2 0", "M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2 -2v-7", "M9 21v-6a2 2 0 0 1 2 -2h2a2 2 0 0 1 2 2v6"],
  // عمارة: مبانٍ متجاورة — tabler `buildings`.
  building: ["M4 21v-15c0 -1 1 -2 2 -2h5c1 0 2 1 2 2v15", "M16 8h2c1 0 2 1 2 2v11", "M3 21h18", "M10 12v.01", "M10 16v.01", "M10 8v.01", "M7 12v.01", "M7 16v.01", "M7 8v.01", "M17 12v.01", "M17 16v.01"],
  // أرض بناء: رافعة — tabler `crane`.
  building_land: ["M6 21h6", "M9 21v-18l-6 6h18", "M9 3l10 6", "M17 9v4a2 2 0 1 1 -2 2"],
  // أرض زراعية: برعم — tabler `seedling`.
  farm_land: ["M12 10a6 6 0 0 0 -6 -6h-3v2a6 6 0 0 0 6 6h3", "M12 14a6 6 0 0 1 6 -6h3v1a6 6 0 0 1 -6 6h-3", "M12 20l0 -10"],
  // محل: واجهةٌ بمظلّة — tabler `building-store`.
  shop: ["M3 21l18 0", "M3 7v1a3 3 0 0 0 6 0v-1m0 1a3 3 0 0 0 6 0v-1m0 1a3 3 0 0 0 6 0v-1h-18l2 -4h14l2 4", "M5 21l0 -10.15", "M19 21l0 -10.15", "M9 21v-4a2 2 0 0 1 2 -2h2a2 2 0 0 1 2 2v4"],
  // صيدلية: حبّةُ دواء — tabler `pill`.
  pharmacy: ["M4.5 12.5l8 -8a4.94 4.94 0 0 1 7 7l-8 8a4.94 4.94 0 0 1 -7 -7", "M8.5 8.5l7 7"],
  // مكتب إداري: حقيبة — tabler `briefcase`.
  office: ["M3 9a2 2 0 0 1 2 -2h14a2 2 0 0 1 2 2v9a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2l0 -9", "M8 7v-2a2 2 0 0 1 2 -2h4a2 2 0 0 1 2 2v2", "M12 12l0 .01", "M3 13a20 20 0 0 0 18 0"],
  // استوديو: وحدةٌ مفروشة — tabler `armchair`.
  studio: ["M5 11a2 2 0 0 1 2 2v2h10v-2a2 2 0 1 1 4 0v4a2 2 0 0 1 -2 2h-14a2 2 0 0 1 -2 -2v-4a2 2 0 0 1 2 -2", "M5 11v-5a3 3 0 0 1 3 -3h8a3 3 0 0 1 3 3v5", "M6 19v2", "M18 19v2"],
  // غرفة: باب — tabler `door`.
  room: ["M14 12v.01", "M3 21h18", "M6 21v-16a2 2 0 0 1 2 -2h8a2 2 0 0 1 2 2v16"],
  // استراحة: مظلّةُ شاطئ — tabler `beach`.
  rest_house: ["M17.553 16.75a7.5 7.5 0 0 0 -10.606 0", "M18 3.804a6 6 0 0 0 -8.196 2.196l10.392 6a6 6 0 0 0 -2.196 -8.196", "M16.732 10c1.658 -2.87 2.225 -5.644 1.268 -6.196c-.957 -.552 -3.075 1.326 -4.732 4.196", "M15 9l-3 5.196", "M3 19.25a2.4 2.4 0 0 1 1 -.25a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 2 1a2.4 2.4 0 0 0 2 1a2.4 2.4 0 0 0 2 -1a2.4 2.4 0 0 1 2 -1a2.4 2.4 0 0 1 1 .25"],
  // كشك: مشروبٌ على الطريق — tabler `coffee`.
  kiosk: ["M3 14c.83 .642 2.077 1.017 3.5 1c1.423 .017 2.67 -.358 3.5 -1c.83 -.642 2.077 -1.017 3.5 -1c1.423 -.017 2.67 .358 3.5 1", "M8 3a2.4 2.4 0 0 0 -1 2a2.4 2.4 0 0 0 1 2", "M12 3a2.4 2.4 0 0 0 -1 2a2.4 2.4 0 0 0 1 2", "M3 10h14v5a6 6 0 0 1 -6 6h-2a6 6 0 0 1 -6 -6v-5", "M16.746 16.726a3 3 0 1 0 .252 -5.555"],
  // مستودع — tabler `building-warehouse`.
  warehouse: ["M3 21v-13l9 -4l9 4v13", "M13 13h4v8h-10v-6h6", "M13 21v-9a1 1 0 0 0 -1 -1h-2a1 1 0 0 0 -1 1v3"],
  // مجمع: مبانٍ وبيوت — tabler `building-community`.
  compound: ["M8 9l5 5v7h-5v-4m0 4h-5v-7l5 -5m1 1v-6a1 1 0 0 1 1 -1h10a1 1 0 0 1 1 1v17h-8", "M13 7l0 .01", "M17 7l0 .01", "M17 11l0 .01", "M17 15l0 .01"],
  // ورشة: أدوات — tabler `tools`.
  workshop: ["M3 21h4l13 -13a1.5 1.5 0 0 0 -4 -4l-13 13v4", "M14.5 5.5l4 4", "M12 8l-5 -5l-4 4l5 5", "M7 8l-1.5 1.5", "M16 12l5 5l-4 4l-5 -5", "M16 17l-1.5 1.5"],
  // مزرعة: جرّار — tabler `tractor`.
  farm: ["M3 15a4 4 0 1 0 8 0a4 4 0 1 0 -8 0", "M7 15l0 .01", "M17 17a2 2 0 1 0 4 0a2 2 0 1 0 -4 0", "M10.5 17l6.5 0", "M20 15.2v-4.2a1 1 0 0 0 -1 -1h-6l-2 -5h-6v6.5", "M18 5h-1a1 1 0 0 0 -1 1v4"],
  // مصنع — tabler `building-factory-2`.
  factory: ["M3 21h18", "M5 21v-12l5 4v-4l5 4h4", "M19 21v-8l-1.436 -9.574a.5 .5 0 0 0 -.495 -.426h-1.145a.5 .5 0 0 0 -.494 .418l-1.43 8.582", "M9 17h1", "M14 17h1"],
  // محطة: مضخّةُ وقود — tabler `gas-station`.
  station: ["M14 11h1a2 2 0 0 1 2 2v3a1.5 1.5 0 0 0 3 0v-7l-3 -3", "M4 20v-14a2 2 0 0 1 2 -2h6a2 2 0 0 1 2 2v14", "M3 20l12 0", "M18 7v1a1 1 0 0 0 1 1h1", "M4 11l10 0"],
  // برج: ناطحة — tabler `building-skyscraper`.
  tower: ["M3 21l18 0", "M5 21v-14l8 -4v18", "M19 21v-10l-6 -4", "M9 9l0 .01", "M9 12l0 .01", "M9 15l0 .01", "M9 18l0 .01"],
};

/** الخصائص. */
export const FACT_SHAPES = {
  // غرفة نوم — tabler `bed`.
  bedroom: ["M5 9a2 2 0 1 0 4 0a2 2 0 1 0 -4 0", "M22 17v-3h-20", "M2 8v9", "M12 14h10v-2a3 3 0 0 0 -3 -3h-7v5"],
  // صالة — tabler `sofa`.
  living: ["M4 11a2 2 0 0 1 2 2v1h12v-1a2 2 0 1 1 4 0v5a1 1 0 0 1 -1 1h-18a1 1 0 0 1 -1 -1v-5a2 2 0 0 1 2 -2", "M4 11v-3a3 3 0 0 1 3 -3h10a3 3 0 0 1 3 3v3", "M12 5v9"],
  // حمّام — tabler `bath`.
  bathroom: ["M4 12h16a1 1 0 0 1 1 1v3a4 4 0 0 1 -4 4h-10a4 4 0 0 1 -4 -4v-3a1 1 0 0 1 1 -1", "M6 12v-7a2 2 0 0 1 2 -2h3v2.25", "M4 21l1 -1.5", "M20 21l-1 -1.5"],
  // مساحة — tabler `ruler-measure`.
  area: ["M19.875 12c.621 0 1.125 .512 1.125 1.143v5.714c0 .631 -.504 1.143 -1.125 1.143h-15.875a1 1 0 0 1 -1 -1v-5.857c0 -.631 .504 -1.143 1.125 -1.143h15.75", "M9 12v2", "M6 12v3", "M12 12v3", "M18 12v3", "M15 12v2", "M3 3v4", "M3 5h18", "M21 3v4"],
  // الدور — tabler `stairs`.
  floor: ["M22 5h-5v5h-5v5h-5v5h-5"],
  // التشطيب — tabler `paint`.
  finishing: ["M5 5a2 2 0 0 1 2 -2h10a2 2 0 0 1 2 2v2a2 2 0 0 1 -2 2h-10a2 2 0 0 1 -2 -2l0 -2", "M19 6h1a2 2 0 0 1 2 2a5 5 0 0 1 -5 5l-5 0v2", "M10 16a1 1 0 0 1 1 -1h2a1 1 0 0 1 1 1v4a1 1 0 0 1 -1 1h-2a1 1 0 0 1 -1 -1l0 -4"],
} as const;

export type Fact = keyof typeof FACT_SHAPES;

const attrs = (size: number) => ({
  width: size,
  height: size,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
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
    ` stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${paths}</svg>`
  );
}
