import { notFound } from "next/navigation";
import type { Metadata } from "next";

import { Band } from "@/components/Band";
import { EgyptMap } from "@/components/EgyptMap";
import { ListingGrid } from "@/components/ListingGrid";
import { ResultsMap } from "@/components/ResultsMap";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { UtilityBar } from "@/components/UtilityBar";
import {
  fetchAreaByPath,
  fetchAreaShapes,
  fetchAreasWithListings,
} from "@/lib/api/areas";
import { searchListings } from "@/lib/api/listings";
import { toCardView, toMapView } from "@/lib/listing-view";
import { getLocale } from "@/lib/i18n/server";

/**
 * صفحةُ المركز — آخرُ درجةٍ لها صفحة.
 *
 * ═══ ولمَ خريطةٌ مُبلَّطةٌ هنا ومضلّعاتُنا هناك ═══
 *
 * على الرئيسية وصفحةِ المحافظة السؤالُ «أين المعروض؟» — وجوابُه مساحاتٌ
 * مُلوَّنةٌ تُقرأ في لقطة. وهنا السؤالُ تغيّر: الباحثُ اختار مركزَه، ويريد
 * **أين هذا العقارُ من الشارع الذي يعرفه**. والمضلّعُ الإداريُّ لا يُجيب ذلك:
 * لا طريقَ فيه ولا معلَم. فالبلاطاتُ هنا، وهي الدرجةُ التي طلبها مالك المنتج.
 *
 * ومنذ `0016` صارت للقرى حدودٌ مرسومة، فتُضاف خريطةُ قرىً **داخل قسم القرى**
 * لا بدلاً من المُبلَّطة: تلك تُجيب «أين العقارُ من الشارع»، وهذه «أيُّ قريةٍ
 * فيها معروض». سؤالان، فطبقتان.
 *
 * ═══ والقرى تُعرض ولا صفحاتِ لها ═══
 *
 * MELK-0040: «ولا صفحاتِ قرىً اليوم، فلا رابطَ مفهرَسٌ يُكسَر إن رُوجع النقلُ
 * الصوتيُّ لاحقاً» — و`name_en` للقرى نقلٌ آليٌّ لا ترجمةٌ معتمدة. فهي تُسرَد
 * هنا وتُرشِّح النتائج، ولا تحمل مسارات.
 *
 * والمقاييسُ تبقى على المركز (MELK-0033): القريةُ عنوانٌ لا مقياس.
 */
type Params = { params: Promise<{ gov: string; markaz: string }> };

async function load(gov: string, markaz: string) {
  const area = await fetchAreaByPath([gov, markaz]);
  if (!area || area.node.level !== 2) return null;

  // **اسمُ الأب يُجلب صراحةً**: العقدةُ تحمل `parent_id` لا اسمَه، وفتاتُ
  // الخبز بـ«المحافظة» بدل «الشرقية» يُفقد الزائرَ موضعَه.
  const [counts, page, parent, shapes] = await Promise.all([
    fetchAreasWithListings(undefined, area.node.id),
    searchListings({ areaId: area.node.id }),
    fetchAreaByPath([gov]),
    // حدودُ قرى هذا المركز وحدَه — `0016` حملها، و`shapes` يُرجع فارغاً إن
    // لم تُطبَّق الهجرةُ بعد، فتبقى القائمةُ وحدَها: تعطُّلٌ ظاهرٌ لا صامت.
    fetchAreaShapes({ parentId: area.node.id }),
  ]);
  return {
    area, counts, page, shapes,
    parentName: parent?.node.name_ar ?? null,
  };
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { gov, markaz } = await params;
  const data = await load(gov, markaz);
  if (!data) return { title: "لم يوجد المركز — مِلْك" };

  const name = data.area.node.name_ar;
  const total = data.page?.total ?? 0;
  return {
    title: `عقارات ${name} — مِلْك`,
    description:
      total > 0
        ? `${total} إعلانا في ${name}، كلها من ملاكها، على الخريطة وبتاريخ السعر.`
        : `${name} على مِلْك. لا إعلانات منشورة بعد.`,
    robots: total > 0 ? undefined : { index: false, follow: true },
  };
}

export default async function MarkazPage({ params }: Params) {
  const { gov, markaz } = await params;
  const data = await load(gov, markaz);
  if (!data) notFound();

  const { area, counts, page, parentName, shapes } = data;
  const name = area.node.name_ar;
  const items = page?.items ?? [];
  const total = page?.total ?? 0;
  const locale = await getLocale();
  const mapped = items
    .map((item) => toMapView(item, locale))
    .filter((m): m is NonNullable<typeof m> => m !== null);
  const villageCounts = new Map(counts.map((c) => [c.id, c.listing_count ?? 0]));

  return (
    <>
      <UtilityBar />
      <TopBar current="/listings" />

      <Band tone="mist">
        <nav aria-label="فتات الخبز" className="mb-5 text-small text-muted">
          <a className="hover:text-title" href="/">مصر</a>
          <span className="mx-2 text-faint" aria-hidden="true">/</span>
          <a className="hover:text-title" href={`/eg/${gov}`}>
            {parentName ?? "المحافظة"}
          </a>
          <span className="mx-2 text-faint" aria-hidden="true">/</span>
          <span className="text-title">{name}</span>
        </nav>

        <h1 className="font-display text-display leading-tight text-title">
          عقارات <span className="text-brand-deep">{name}</span>
        </h1>
        <p className="mt-3 max-w-[62ch] text-body text-muted">
          {total > 0
            ? `${total} إعلانا منشورا، كل منها من مالكه، وكل دبوس موضع عقاره.`
            : `لا إعلانات منشورة في ${name} بعد.`}
        </p>
      </Band>

      {mapped.length ? (
        <Band tone="paper">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <h2 className="font-display text-title text-title">
              {name} على الخريطة
            </h2>
            <p className="text-small text-muted">
              كل دبوس موضع عقار معروض.
            </p>
          </div>
          <ResultsMap
            listings={mapped}
            tileUrl={process.env.TILE_URL}
            tileAttribution={process.env.TILE_ATTRIBUTION}
            satelliteUrl={process.env.TILE_URL_SATELLITE}
            satelliteAttribution={process.env.TILE_ATTRIBUTION_SATELLITE}
          />
        </Band>
      ) : null}

      {/* ═══ القرى والنجوع ═══
          تُسرَد وتُرشِّح، ولا صفحاتِ لها (MELK-0040). والعددُ من الترشيح لا
          من ادّعاء: ما لا إعلانَ فيه يُكتب «—» لا يُخفى. */}
      {area.children.length ? (
        <Band tone="mist">
          <h2 className="mb-2 font-display text-title text-title">
            قرى {name} ونجوعها
          </h2>
          <p className="mb-5 max-w-[62ch] text-small text-muted">
            {area.children.length} قرية وشياخة. القرية عنوان يضيق البحث،
            ولا تقاس بها السوق — المقاييس على المركز.
          </p>
          {/* **مضلّعاتٌ هنا وبلاطٌ فوق، ولا تناقض**: الخريطةُ المُبلَّطةُ أعلاه
              تُجيب «أين هذا العقارُ من الشارع»، وهذه تُجيب «أيُّ قرية فيها
              معروض» — سؤالان مختلفان لا طبقتان متنافستان. والنقرُ يُرشِّح
              النتائجَ ولا يفتح صفحةً: القريةُ بلا صفحةٍ كما هي (MELK-0040). */}
          {shapes.length ? (
            <div className="mb-8">
              <EgyptMap
                shapes={shapes}
                counts={counts}
                hrefs={Object.fromEntries(shapes.map((s) => [s.id, `/listings?area_id=${encodeURIComponent(s.id)}`]))}
                listTitle={`أكثر قرى ${name} عرضا`}
              />
            </div>
          ) : null}

          <ul className="grid gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-4">
            {area.children.map((child) => {
              const n = villageCounts.get(child.id) ?? 0;
              return (
                <li key={child.id}>
                  <a
                    className="flex items-baseline justify-between gap-2 border-b border-hair py-2 text-small text-title hover:text-brand-deep hover:no-underline"
                    href={`/listings?area_id=${encodeURIComponent(child.id)}`}
                  >
                    <span className="truncate">{child.name_ar}</span>
                    <span className="shrink-0 tabular-nums text-faint">
                      {n > 0 ? n : "—"}
                    </span>
                  </a>
                </li>
              );
            })}
          </ul>
        </Band>
      ) : null}

      {items.length ? (
        <Band tone="paper">
          <h2 className="mb-5 font-display text-title text-title">
            إعلانات {name}
          </h2>
          <ListingGrid listings={items.map(toCardView)} />
          {total > items.length ? (
            <p className="mt-7">
              <a
                className="inline-flex min-h-11 items-center border border-edge px-6 text-small font-semibold text-title hover:border-shell hover:bg-shell hover:text-on-dark hover:no-underline"
                href={`/listings?area_id=${encodeURIComponent(area.node.id)}`}
              >
                كل الإعلانات ({total})
              </a>
            </p>
          ) : null}
        </Band>
      ) : null}

      <SiteFooter />
    </>
  );
}
