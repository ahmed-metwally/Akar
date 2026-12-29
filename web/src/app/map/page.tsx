import type { Metadata } from "next";
import { ResultsMap } from "@/components/ResultsMap";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { searchListings } from "@/lib/api/listings";
import { toMapView } from "@/lib/listing-view";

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

  // **الخريطةُ تُقرأ بالكثافة**، وعشرون دبّوساً على محافظةٍ كاملةٍ تبدو سوقاً
  // خاوية. و`SeekerQuery` لا تحمل حجمَ الصفحة اليوم — فحين تحمله يُرفع هنا،
  // ولا يُضاف وسيطٌ في العقد لأجل هذه الصفحة وحدَها.
  const page = await searchListings({ purpose, sort: "newest" });
  const pins = (page?.items ?? [])
    .map(toMapView)
    .filter((m): m is NonNullable<typeof m> => m !== null);

  return (
    <>
      <TopBar current="/map" />
      <main className="mappage">
        <div className="mappage__bar">
          <h1 className="mappage__title">الخريطة</h1>
          <nav className="mappage__modes" aria-label="الغرض">
            <a
              className={`mappage__mode${purpose === "sale" ? " is-on" : ""}`}
              href="/map"
            >
              للبيع
            </a>
            <a
              className={`mappage__mode${purpose === "rent" ? " is-on" : ""}`}
              href="/map?purpose=rent"
            >
              للإيجار
            </a>
          </nav>
          <p className="mappage__count">
            {pins.length
              ? `${pins.length} عقاراً على الخريطة`
              : page === null
                ? "تعذّر الوصولُ إلى الخدمة الآن"
                : "لا عقاراتٍ معروضةً بهذا الغرض"}
          </p>
          <a className="mappage__list" href={`/listings?purpose=${purpose}`}>
            عرضُ القائمة
          </a>
        </div>
        <ResultsMap
          listings={pins}
          tileUrl={process.env.TILE_URL}
          tileAttribution={process.env.TILE_ATTRIBUTION}
          satelliteUrl={process.env.TILE_URL_SATELLITE}
          satelliteAttribution={process.env.TILE_ATTRIBUTION_SATELLITE}
          fill
        />
      </main>
      <SiteFooter />
    </>
  );
}
