import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { FilterBar } from "@/components/FilterBar";
import { ListingGrid } from "@/components/ListingGrid";
import { ResultsToolbar } from "@/components/ResultsToolbar";
import { searchListings } from "@/lib/api/listings";
import { readPurpose } from "@/lib/display";
import { toCardView } from "@/lib/listing-view";
import { SHARQIA_MARKAZ } from "@/lib/markaz";

type Params = Record<string, string | string[] | undefined>;

/** ما يُقرأ على شريط النتائج مقابلَ ما يُرسَل في الرابط. */
const ORDER_LABEL: Record<string, string> = {
  newest: "الأحدث نشراً",
  price_asc: "الأقلّ سعراً",
  price_desc: "الأعلى سعراً",
};

/** أولُ قيمةٍ فقط: `?markaz=أ&markaz=ب` لا يُوسِّع البحثَ من خلف المرشِّح. */
function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Params>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  return {
    title: "الإعلانات — مِلْك",
    alternates: {
      canonical: purpose === "rent" ? "/listings?purpose=rent" : "/listings",
    },
  };
}

export default async function ListingsPage({
  searchParams,
}: {
  searchParams: Promise<Params>;
}) {
  const params = await searchParams;
  const purpose = readPurpose(params.purpose);
  const q = one(params.q);
  const markaz = one(params.markaz);
  const type = one(params.type);
  const budget = one(params.budget);
  const sort = one(params.sort);
  const page = await searchListings({
    q,
    purpose,
    markaz,
    type,
    budget,
    sort,
    page: one(params.page),
  });

  const items = page?.items ?? [];
  const current = page?.page ?? 1;
  const keep = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    const single = one(value);
    if (single && key !== "page") keep.set(key, single);
  }
  const pageHref = (number: number) => {
    const next = new URLSearchParams(keep);
    if (number > 1) next.set("page", String(number));
    const query = next.toString();
    return query ? `/listings?${query}` : "/listings";
  };

  return (
    <AppShell
      current="/listings"
      crumb="الإعلانات"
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
      <FilterBar
        q={q}
        purpose={purpose}
        markaz={markaz}
        type={type}
        budget={budget}
        sort={sort}
        markazOptions={SHARQIA_MARKAZ}
      />

      {/*
        السطرُ الثابت من MELK-0017: يُعرض مرةً على الصفحة، **لا وسماً على كل
        بطاقة**. ووسمٌ على بطاقةٍ دون أخرى يُعيد بناء سلّم الثقة الذي هُدم.
      */}
      {page && items.length > 0 ? (
        <p className="section__hint" style={{ marginBottom: 14 }}>
          كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط.
        </p>
      ) : null}

      <ListingGrid listings={items.map(toCardView)} unavailable={page === null} />

      {page && (current > 1 || page.has_next) ? (
        <nav className="pager" aria-label="صفحاتُ النتائج">
          {current > 1 ? (
            <a className="btn btn--outline btn--sm" href={pageHref(current - 1)}>
              الصفحةُ السابقة
            </a>
          ) : (
            <span />
          )}
          <span className="pager__at">صفحة {current}</span>
          {page.has_next ? (
            <a className="btn btn--outline btn--sm" href={pageHref(current + 1)}>
              الصفحةُ التالية
            </a>
          ) : (
            <span />
          )}
        </nav>
      ) : null}
    </AppShell>
  );
}
