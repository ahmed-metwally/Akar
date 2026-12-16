import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { ListingGrid } from "@/components/ListingGrid";
import { ResultsToolbar } from "@/components/ResultsToolbar";
import { searchListings } from "@/lib/api/listings";
import { readPurpose } from "@/lib/display";
import { toCardView } from "@/lib/listing-view";
import { SHARQIA_MARKAZ } from "@/lib/markaz";

type Params = Record<string, string | string[] | undefined>;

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
  const result = await searchListings({
    purpose,
    markaz: one(params.markaz),
    type: one(params.type),
    budget: one(params.budget),
    page: one(params.page),
  });

  const page = result.state === "ok" ? result.data : null;
  const items = page?.items ?? [];
  const current = page?.page ?? 1;
  // العددُ إجمالياً أو لا شيء: صفحةٌ أولى بلا تالية هي النتيجةُ كلُّها.
  const total = page && page.page === 1 && !page.has_next ? items.length : null;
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
      purpose={purpose}
      markazOptions={SHARQIA_MARKAZ}
      filters={{
        markaz: one(params.markaz),
        kind: one(params.type),
        budget: one(params.budget),
      }}
      crumb="الإعلانات"
      toolbar={<ResultsToolbar count={total} orderLabel="الأحدث نشراً" />}
    >
      {/*
        السطرُ الثابت من MELK-0017: يُعرض مرةً على الصفحة، **لا وسماً على كل
        بطاقة**. ووسمٌ على بطاقةٍ دون أخرى يُعيد بناء سلّم الثقة الذي هُدم.
      */}
      {page && items.length > 0 ? (
        <p className="section__hint" style={{ marginBottom: 14 }}>
          كلُّ العقارات المنشورة على مِلْك مُتحقَّقة بنفس الشرط.
        </p>
      ) : null}

      <ListingGrid
        listings={items.map(toCardView)}
        unavailable={result.state === "unavailable"}
        rejected={result.state === "rejected"}
        stalePage={current > 1}
      />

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
