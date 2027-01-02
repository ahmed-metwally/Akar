import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { SearchTabs, readSection } from "@/components/SearchTabs";
import { FilterBar } from "@/components/FilterBar";
import { ListingGrid } from "@/components/ListingGrid";
import { ResultsMap } from "@/components/ResultsMap";
import { ViewSwitch } from "@/components/ViewSwitch";
import { ResultsToolbar } from "@/components/ResultsToolbar";
import { searchListings } from "@/lib/api/listings";
import { countLabel, readPurpose } from "@/lib/display";
import { toCardView, toMapView } from "@/lib/listing-view";
import { fetchAreaChildren, fetchGovernorates } from "@/lib/api/areas";
import { btnClass } from "@/components/Btn";
import { placeNames, withPlaceNames } from "@/lib/i18n/places";
import { getT } from "@/lib/i18n/server";
import { localHref } from "@/lib/i18n/locale";

type Params = Record<string, string | string[] | undefined>;

/** ما يُقرأ على شريط النتائج مقابلَ ما يُرسَل في الرابط. */
const ORDER_LABEL: Record<string, string> = {
  newest: "الأحدث نشرا",
  price_asc: "الأقل سعرا",
  price_desc: "الأعلى سعرا",
  area_desc: "الأكبر مساحة",
  area_asc: "الأصغر مساحة",
};

/** أولُ قيمةٍ فقط: `?area_id=أ&area_id=ب` لا يُوسِّع البحثَ من خلف المرشِّح. */
function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Params>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  const { t, locale } = await getT();
  return {
    title: t("الإعلانات — مِلْك"),
    alternates: {
      canonical: localHref(locale, purpose === "rent" ? "/listings?purpose=rent" : "/listings"),
    },
  };
}

export default async function ListingsPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const { t, locale } = await getT();
  const purpose = readPurpose(params.purpose);
  // **أسماءُ الرابط هي أسماءُ العقد هنا بقصد** (`min_price` لا `minPrice`):
  // الرابطُ يُنسَخ ويُلصَق ويُشارَك، وتسميتان لشيءٍ واحد تجعلان قراءتَه حزراً.
  // **المحافظةُ والمركزُ معرّفان لا اسمان** (MELK-0038): الشجرةُ 365 مركزاً في
  // 27 محافظة، وأسماءٌ تتكرّر بينها. والمُرسَلُ `area_id`، والترشيحُ عليه يشمل
  // العقدةَ وما تحتها — فاختيارُ محافظةٍ وحدَها يُرجع كلَّ مراكزها.
  const governorate = one(params.gov);
  const chosenArea = one(params.area_id);
  const section = readSection(one(params.section));
  const state = {
    section,
    q: one(params.q),
    purpose,
    governorate,
    areaId: chosenArea || governorate,
    type: one(params.type),
    minPrice: one(params.min_price),
    maxPrice: one(params.max_price),
    minRooms: one(params.min_rooms),
    minBathrooms: one(params.min_bathrooms),
    finishing: one(params.finishing),
    minArea: one(params.min_area),
    maxArea: one(params.max_area),
    sort: one(params.sort),
  };
  const sort = state.sort;
  // **والغرضُ الآخرُ يُعدّ** (تذكرة 296): من بحث «أبوكبير للبيع» فوجد إعلانين
  // لا يعرف أن فيه أربعةً للإيجار، فيظنّ السوقَ كلَّه إعلانين. والسعرُ لا يُحمل
  // إليه: ميزانيةُ البيع بالملايين وإيجارُ الشهر بالآلاف، فحملُها يُرجع صفراً.
  const otherPurpose = purpose === "rent" ? "sale" : "rent";
  const [page, governorates, markazes, other, places] = await Promise.all([
    searchListings({
      ...state,
      // `budget` نطاقٌ مُسمّى يُرسله شريطُ الواجهة وحدَه، ويغلبه الحدّان.
      budget: one(params.budget),
      page: one(params.page),
    }),
    fetchGovernorates(),
    governorate ? fetchAreaChildren(governorate, "2") : Promise.resolve([]),
    searchListings({ ...state, purpose: otherPurpose, minPrice: undefined, maxPrice: undefined }),
    placeNames(locale),
  ]);

  const items = withPlaceNames(page?.items ?? [], places);
  const current = page?.page ?? 1;
  const keep = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    const single = one(value);
    if (single && key !== "page") keep.set(key, single);
  }
  // **الوضعُ في العنوان** كي تُفهرَس الخريطةُ وتُشارَك ويعمل زرُّ الرجوع.
  const view = one(params.view) === "map" ? "map" : "list";
  const viewHref = (next: "list" | "map") => {
    const q = new URLSearchParams(keep);
    q.delete("view");
    if (next === "map") q.set("view", "map");
    const query = q.toString();
    return localHref(locale, query ? `/listings?${query}` : "/listings");
  };

  const otherTotal = other?.total ?? 0;
  const otherHref = (() => {
    const next = new URLSearchParams(keep);
    for (const key of ["purpose", "min_price", "max_price", "budget"]) next.delete(key);
    if (otherPurpose === "rent") next.set("purpose", "rent");
    const query = next.toString();
    return localHref(locale, query ? `/listings?${query}` : "/listings");
  })();

  const pageHref = (number: number) => {
    const next = new URLSearchParams(keep);
    if (number > 1) next.set("page", String(number));
    const query = next.toString();
    return localHref(locale, query ? `/listings?${query}` : "/listings");
  };

  return (
    <AppShell
      current="/listings"
      crumb={t("الإعلانات")}
      toolbar={
        <ResultsToolbar
          // العددُ الكلّي لا طولُ الصفحة: «20 إعلاناً» على صفحةٍ من خمسين
          // يُقرأ أن هذا كلُّ السوق، فينصرف الباحث وهو يظنّ أن لا شيءَ هنا.
          count={page?.total ?? null}
          orderLabel={ORDER_LABEL[sort ?? "newest"] ?? ORDER_LABEL.newest!}
        />
      }
    >
      {/*
        **سطحُ التصفية الوحيد.** وكان معه نموذجٌ في القائمة الجانبية يسأل
        الأسئلةَ نفسَها، فحُذف من هناك: سطحان على شاشةٍ واحدة لا يعرف الزائرُ
        أيَّهما يعمل.
      */}
      <SearchTabs section={section} params={Object.fromEntries(keep)} locale={locale} />
      <FilterBar state={state} governorates={governorates} markazes={markazes} />
      {otherTotal > 0 ? (
        <p className="otherpurpose">
          <a href={otherHref}>
            {countLabel(otherTotal, {
              zero: "",
              one: "وإعلان واحد",
              two: "وإعلانان",
              few: "و# إعلانات",
              many: "و# إعلانا",
              other: "و# إعلان",
            }, locale)}{" "}
            {otherPurpose === "rent" ? t("للإيجار في نفس البحث ←") : t("للبيع في نفس البحث ←")}
          </a>
        </p>
      ) : null}

      {/*
        السطرُ الثابت من MELK-0017: يُعرض مرةً على الصفحة، **لا وسماً على كل
        بطاقة**. ووسمٌ على بطاقةٍ دون أخرى يُعيد بناء سلّم الثقة الذي هُدم.
      */}
      {page && items.length > 0 ? (
        <p className="section__hint" style={{ marginBottom: 14 }}>
          {t("كل العقارات المنشورة على مِلْك متحققة بنفس الشرط.")}
        </p>
      ) : null}

      {/* ═══ قائمةٌ أو خريطة ═══

          والخريطةُ ترسم **دبابيسَ على المواضع**: العقدُ يحمل `location` الدقيق
          منذ قرارِ ٢٤ ديسمبر ٢٠٢٦ — والتفصيل في `ResultsMap`.

          والقائمةُ تبقى تحت الخريطة لا تُستبدَل بها: الخريطةُ تُجيب «أين»،
          والبطاقةُ تُجيب «بكم وما هو». ومن أخفى إحداهما أجبر الباحثَ على
          التبديل بينهما لكلِّ إعلان. */}
      <div className="mb-4 flex items-center justify-between gap-4">
        <ViewSwitch view={view} hrefFor={viewHref} locale={locale} />
        {view === "map" ? (
          <p className="text-small text-muted">
            {t("كل دبوس موضع عقار معروض.")}
          </p>
        ) : null}
      </div>

      {view === "map" ? (
        <div className="mb-7">
          <ResultsMap
            listings={items
              .map((item) => toMapView(item, locale))
              .filter((m): m is NonNullable<typeof m> => m !== null)}
            tileUrl={process.env.TILE_URL}
            tileAttribution={process.env.TILE_ATTRIBUTION}
            satelliteUrl={process.env.TILE_URL_SATELLITE}
            satelliteAttribution={process.env.TILE_ATTRIBUTION_SATELLITE}
          />
        </div>
      ) : null}

      <ListingGrid listings={items.map(toCardView)} unavailable={page === null} section={section} />

      {page && (current > 1 || page.has_next) ? (
        <nav className="pager" aria-label={t("صفحات النتائج")}>
          {current > 1 ? (
            <a className={btnClass("outline", "sm")} href={pageHref(current - 1)}>
              {t("الصفحة السابقة")}
            </a>
          ) : (
            <span />
          )}
          <span className="pager__at">{t("صفحة {n}", { n: current })}</span>
          {page.has_next ? (
            <a className={btnClass("outline", "sm")} href={pageHref(current + 1)}>
              {t("الصفحة التالية")}
            </a>
          ) : (
            <span />
          )}
        </nav>
      ) : null}
    </AppShell>
  );
}
