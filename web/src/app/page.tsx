import { ResultsToolbar } from "@/components/ResultsToolbar";
import { SearchFacets } from "@/components/SearchFacets";
import { ShellBar } from "@/components/ShellBar";
import { TabBar } from "@/components/TabBar";
import type { Metadata } from "next";
import type { Purpose } from "@/lib/display";

// هيكلُ سطح الباحث (تذكرة 03). وصفوفُ الإعلانات وصفحةُ الإعلان في تذكرة 04،
// وهي تقف على تذكرة 01: الـ Gateway اليوم فيه `/api/v1/me` وحده، فلا نقطةَ
// تُقرأ منها إعلانات. وحتى تُبنى، الصفحةُ تعرض حالةَ «لا نتائج» الحقيقية.
//
// وحالةُ «لا نتائج» تقود إلى حفظ بحثٍ لا إلى طريقٍ مسدود (MELK-0011).

function readPurpose(value: string | string[] | undefined): Purpose {
  return value === "rent" ? "rent" : "sale";
}

// الغرضان عنوانان اثنان لا أكثر: أيُّ قيمةٍ أخرى في `?purpose=` تُعرض كصفحة
// البيع، فيلزم رابطٌ قانونيٌّ كي لا تصير نسخاً مفهرسةً لنفس الصفحة.
export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  return {
    alternates: { canonical: purpose === "rent" ? "/?purpose=rent" : "/" },
  };
}

export default async function BrowsePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const purpose = readPurpose((await searchParams).purpose);

  return (
    <div className="app">
      <ShellBar crumb="الإعلانات" />

      <SearchFacets purpose={purpose} markaz={null} markazOptions={[]} />

      <ResultsToolbar count={null} orderLabel="الأحدث نشراً" />

      <main className="content">
        <section className="notice">
          <h1 className="notice__title">لا إعلانات معروضة بعد</h1>
          <p className="notice__body">
            احفظ بحثك، ونُنبّهك عند أول إعلانٍ مطابق — فلا تحتاج أن تعود تتفقّد.
          </p>
          <a className="btn" href="/saved">
            احفظ هذا البحث
          </a>
        </section>
      </main>

      <TabBar current="/" />
    </div>
  );
}
