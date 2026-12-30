import type { Metadata } from "next";
import { cookies } from "next/headers";
import { MapDetailPanel, MapLoginGate } from "@/components/MapDetail";
import { MapFilters, type MapFilterState } from "@/components/MapFilters";
import { TypeIcon } from "@/components/type-icons";
import { MapSearch, type MapPlace } from "@/components/MapSearch";
import { ResultsMap, type MapRegion } from "@/components/ResultsMap";
import { fetchAreaChildren, fetchAreaShapes, fetchGovernorates, type AreaShape } from "@/lib/api/areas";
import { countByRegion } from "@/lib/geo";
import { parseView } from "@/lib/map-view";
import { TopBar } from "@/components/TopBar";
import { lookupListing, searchForMap } from "@/lib/api/listings";
import { toMapView } from "@/lib/listing-view";
import { FINISHING_KINDS, PROPERTY_TYPES } from "@/lib/search-filters";
import { SESSION_COOKIE } from "@/lib/session";

export const metadata: Metadata = {
  title: "الخريطة — مِلْك",
  description: "كلُّ المعروض على خريطة مصر، بسعرِ كلِّ عقارٍ على موضعه.",
};

type Params = Record<string, string | string[] | undefined>;
const one = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v);
/** رقمٌ موجبٌ صحيحٌ أو لا شيء — الحقلُ الفارغُ من النموذج يصل `""`. */
const count = (v: string | string[] | undefined) => {
  const raw = one(v);
  return raw && /^[1-9]\d{0,9}$/.test(raw) ? raw : undefined;
};

/**
 * الخريطةُ صفحةٌ قائمةٌ بذاتها (تذكرة 269).
 *
 * ═══ ولماذا صفحةٌ لا `?view=map` ═══
 *
 * **١ · لأنها وجهةٌ لا حالةُ عرض.** من يفتح الخريطةَ يبدأ منها: يمسح حيّاً
 * ويوازن أسعاراً قبل أن يعرف ما يبحث عنه. ووسيطٌ على صفحة النتائج يجعلها
 * خطوةً ثانيةً بعد بحثٍ نصّيّ — وهو عكسُ ترتيب من يبدأ بالمكان.
 *
 * **٢ · وليُشارَك ويُفهرَس.** `/map` عنوانٌ يُرسَل ويُحفَظ، ويفهمه محرّكُ
 * البحث صفحةً لها موضوعُها.
 *
 * **٣ · و`?view=map` يبقى كما هو**: من داخل نتائجِ بحثٍ مُرشَّح، الخريطةُ
 * عرضٌ لتلك النتائج — وهذا استعمالٌ آخرُ لا يُلغى بوجود الصفحة.
 *
 * **والسعرُ على الدبّوس** (MELK-0017): الخريطةُ تُقرأ بالمسح، ودبوسٌ أعمى
 * يجعل المقارنةَ عشرَ نقراتٍ بدل نظرة.
 */
export default async function MapPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const purpose = one(params.purpose) === "rent" ? "rent" : "sale";
  const typeParam = one(params.type);
  const type = PROPERTY_TYPES.some((t) => t.value === typeParam) ? typeParam : undefined;
  const view = parseView(one(params.v));
  const listingId = one(params.listing);
  const areaParam = one(params.area);
  const finishingParam = one(params.finishing);
  const filters: MapFilterState = {
    purpose,
    type,
    area: areaParam,
    minPrice: count(params.min_price),
    maxPrice: count(params.max_price),
    minArea: count(params.min_area),
    maxArea: count(params.max_area),
    rooms: count(params.rooms),
    baths: count(params.baths),
    finishing: FINISHING_KINDS.some((f) => f.value === finishingParam) ? finishingParam : undefined,
  };

  // الرابطُ هو الحالة: الغرضُ والنوعُ والموضع. وكلُّ رابطٍ هنا يحفظ ما لم يغيّره.
  const href = (change: Record<string, string | undefined>) => {
    const next = new URLSearchParams();
    const merged = {
      purpose: purpose === "rent" ? "rent" : undefined,
      type,
      area: areaParam,
      min_price: filters.minPrice,
      max_price: filters.maxPrice,
      min_area: filters.minArea,
      max_area: filters.maxArea,
      rooms: filters.rooms,
      baths: filters.baths,
      finishing: filters.finishing,
      v: one(params.v),
      ...change,
    };
    for (const [k, v] of Object.entries(merged)) if (v) next.set(k, v);
    const qs = next.toString();
    return qs ? `/map?${qs}` : "/map";
  };

  // ═══ مصرُ مقسّمةً، ثم المكانُ المختار (تذكرة 281) ═══
  // بلا `area`: المحافظاتُ وعلى كلٍّ عددُها، ولا دبّوس — ألفُ دبّوسٍ على بلدٍ كاملٍ
  // كتلةٌ لا تُقرأ. ومحافظةٌ: مراكزُها ودبابيسُها. ومركزٌ: هو بين جيرانه، ودبابيسُه.
  const [governorates, markazes, govShapes] = await Promise.all([
    fetchGovernorates(),
    fetchAreaChildren(undefined, "2"),
    fetchAreaShapes({ level: 1 }),
  ]);
  const govById = new Map(governorates.map((g) => [g.id, g]));
  const area = areaParam
    ? (governorates.find((g) => g.id === areaParam) ?? markazes.find((m) => m.id === areaParam) ?? null)
    : null;
  const gov = area ? (area.level === 1 ? area : (govById.get(area.parent_id ?? "") ?? null)) : null;
  // الموضعُ القديمُ لا يُفتح على مكانٍ جديد: من اختار محافظةً يريد أن يراها كلَّها.
  const areaHref = (id: string | undefined) => href({ area: id, v: undefined, listing: undefined });

  // **كلُّ ما وافق البحثَ لا أحدثُ عشرين**: الخريطةُ تُقرأ بالكثافة. وعلى مستوى
  // مصر تُجلب كذلك — لتُعَدّ بها المحافظاتُ عدّاً يتبع الغرضَ والنوع.
  const [results, childShapes] = await Promise.all([
    searchForMap({
      purpose,
      type,
      sort: "newest",
      minPrice: filters.minPrice,
      maxPrice: filters.maxPrice,
      minArea: filters.minArea,
      maxArea: filters.maxArea,
      minRooms: filters.rooms,
      minBathrooms: filters.baths,
      finishing: filters.finishing,
      ...(area ? { areaId: area.id } : {}),
    }),
    gov ? fetchAreaShapes({ parentId: gov.id }) : Promise.resolve([] as AreaShape[]),
  ]);
  const points = (results?.items ?? [])
    .map(toMapView)
    .filter((m): m is NonNullable<typeof m> => m !== null);
  const total = results?.total ?? 0;
  const pins = area ? points : [];

  const layer = gov ? childShapes : govShapes;
  const counts = countByRegion(layer, points);
  const regions: MapRegion[] = layer.map((shape) => ({
    id: shape.id,
    name: shape.name_ar,
    rings: shape.rings,
    count: counts[shape.id] ?? 0,
    lat: shape.lat,
    lon: shape.lon,
    selected: shape.id === area?.id,
    href: shape.id === area?.id ? undefined : areaHref(shape.id),
  }));
  const focusShape = area
    ? (area.level === 1 ? govShapes : childShapes).find((s) => s.id === area.id)
    : undefined;

  const places: MapPlace[] = [
    ...governorates.map((g) => ({ id: g.id, name: g.name_ar, href: areaHref(g.id) })),
    ...markazes.map((m) => ({
      id: m.id,
      name: m.name_ar,
      parent: govById.get(m.parent_id ?? "")?.name_ar,
      href: areaHref(m.id),
    })),
  ];

  // **التفاصيلُ فوق الخريطة، وللمسجَّل** (MELK-0056 ⑤). وجودُ الجلسة يكفي هنا:
  // ما في اللوحة عامٌّ في صفحة الإعلان، والرقمُ وحدَه تحرسه البوّابة.
  const signedIn = Boolean((await cookies()).get(SESSION_COOKIE)?.value);
  const opened = listingId ? await lookupListing(listingId) : null;
  const detail = opened?.state === "found" ? opened.listing : null;
  const closeHref = href({ listing: undefined });

  return (
    <>
      <TopBar current="/map" />
      <main className="mappage">
        <div className="mappage__bar">
          {/* **أين أنا**: مصر ‹ المحافظة ‹ المركز — وكلُّ خطوةٍ رابطٌ يرجع إليها. */}
          <nav className="mappage__crumbs" aria-label="المكان">
            {area ? <a href={areaHref(undefined)}>مصر</a> : <h1 className="mappage__title">مصر</h1>}
            {gov && area && area.level !== 1 ? (
              <>
                <span aria-hidden="true">‹</span>
                <a href={areaHref(gov.id)}>{gov.name_ar}</a>
              </>
            ) : null}
            {area ? (
              <>
                <span aria-hidden="true">‹</span>
                <h1 className="mappage__title">{area.name_ar}</h1>
              </>
            ) : null}
          </nav>
          <MapSearch places={places} />
          <MapFilters
            state={filters}
            clearHref={href({
              type: undefined, min_price: undefined, max_price: undefined, min_area: undefined,
              max_area: undefined, rooms: undefined, baths: undefined, finishing: undefined,
            })}
          />
          <nav className="mappage__modes" aria-label="الغرض">
            <a className={`mappage__mode${purpose === "sale" ? " is-on" : ""}`} href={href({ purpose: undefined })}>
              للبيع
            </a>
            <a className={`mappage__mode${purpose === "rent" ? " is-on" : ""}`} href={href({ purpose: "rent" })}>
              للإيجار
            </a>
          </nav>
          <p className="mappage__count">
            {results !== null && !area && total
              ? `${total} عقاراً في مصر — اختر محافظةً من الخريطة أو من البحث`
              : pins.length
              ? pins.length < total
                ? `${pins.length} من ${total} عقاراً على الخريطة`
                : `${pins.length} عقاراً على الخريطة`
              : results === null
                ? "تعذّر الوصولُ إلى الخدمة الآن"
                : "لا عقاراتٍ معروضةً بهذا البحث"}
          </p>
          <a
            className="mappage__list"
            href={`/listings?purpose=${purpose}${type ? `&type=${type}` : ""}${area ? `&area_id=${area.id}` : ""}`}
          >
            عرضُ القائمة
          </a>
        </div>

        {/* **شريطُ الأنواع فوق الخريطة** (تذكرة 281): من يمسح الخريطةَ يعرف ما يبحث عنه
            نوعاً قبل أن يعرفه مكاناً، ونقرةٌ واحدةٌ تُبقيه حيث هو. */}
        <nav className="mapchips" aria-label="نوعُ العقار">
          <a className={`mapchips__chip${type ? "" : " is-on"}`} href={href({ type: undefined })}>
            الكل
          </a>
          {PROPERTY_TYPES.map((t) => (
            <a
              key={t.value}
              className={`mapchips__chip${type === t.value ? " is-on" : ""}`}
              href={href({ type: t.value })}
            >
              <TypeIcon type={t.value} size={22} />
              {`${t.plural} ${purpose === "rent" ? "للإيجار" : "للبيع"}`}
            </a>
          ))}
        </nav>

        <div className="mappage__stage">
          <ResultsMap
            listings={pins}
            tileUrl={process.env.TILE_URL}
            tileAttribution={process.env.TILE_ATTRIBUTION}
            satelliteUrl={process.env.TILE_URL_SATELLITE}
            satelliteAttribution={process.env.TILE_ATTRIBUTION_SATELLITE}
            fill
            inPlace
            view={view}
            regions={regions}
            focus={focusShape?.rings ?? null}
          />
          {listingId && signedIn && detail ? (
            <MapDetailPanel listing={detail} closeHref={closeHref} />
          ) : null}
          {listingId && !signedIn && opened?.state !== "missing" ? (
            <MapLoginGate listing={detail} next={href({ listing: listingId })} closeHref={closeHref} />
          ) : null}
        </div>
      </main>
    </>
  );
}
