import type { Metadata } from "next";
import { cookies } from "next/headers";
import { MapDetailPanel, MapLoginGate } from "@/components/MapDetail";
import { ResultsMap } from "@/components/ResultsMap";
import { parseView } from "@/lib/map-view";
import { TopBar } from "@/components/TopBar";
import { lookupListing, searchForMap } from "@/lib/api/listings";
import { toMapView } from "@/lib/listing-view";
import { PROPERTY_TYPES } from "@/lib/search-filters";
import { SESSION_COOKIE } from "@/lib/session";

export const metadata: Metadata = {
  title: "الخريطة — مِلْك",
  description: "كلُّ المعروض على خريطة مصر، بسعرِ كلِّ عقارٍ على موضعه.",
};

type Params = Record<string, string | string[] | undefined>;
const one = (v: string | string[] | undefined) => (Array.isArray(v) ? v[0] : v);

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

  // الرابطُ هو الحالة: الغرضُ والنوعُ والموضع. وكلُّ رابطٍ هنا يحفظ ما لم يغيّره.
  const href = (change: Record<string, string | undefined>) => {
    const next = new URLSearchParams();
    const merged = { purpose: purpose === "rent" ? "rent" : undefined, type, v: one(params.v), ...change };
    for (const [k, v] of Object.entries(merged)) if (v) next.set(k, v);
    const qs = next.toString();
    return qs ? `/map?${qs}` : "/map";
  };

  // **كلُّ ما وافق البحثَ لا أحدثُ عشرين** (تذكرة 281): الخريطةُ تُقرأ بالكثافة.
  const results = await searchForMap({ purpose, type, sort: "newest" });
  const pins = (results?.items ?? [])
    .map(toMapView)
    .filter((m): m is NonNullable<typeof m> => m !== null);
  const total = results?.total ?? 0;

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
          <h1 className="mappage__title">الخريطة</h1>
          <nav className="mappage__modes" aria-label="الغرض">
            <a className={`mappage__mode${purpose === "sale" ? " is-on" : ""}`} href={href({ purpose: undefined })}>
              للبيع
            </a>
            <a className={`mappage__mode${purpose === "rent" ? " is-on" : ""}`} href={href({ purpose: "rent" })}>
              للإيجار
            </a>
          </nav>
          <p className="mappage__count">
            {pins.length
              ? pins.length < total
                ? `${pins.length} من ${total} عقاراً على الخريطة`
                : `${pins.length} عقاراً على الخريطة`
              : results === null
                ? "تعذّر الوصولُ إلى الخدمة الآن"
                : "لا عقاراتٍ معروضةً بهذا البحث"}
          </p>
          <a className="mappage__list" href={`/listings?purpose=${purpose}${type ? `&type=${type}` : ""}`}>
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
              {t.label}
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
