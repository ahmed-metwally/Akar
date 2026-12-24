import { notFound } from "next/navigation";
import type { Metadata } from "next";

import { Band } from "@/components/Band";
import { EgyptMap } from "@/components/EgyptMap";
import { ListingGrid } from "@/components/ListingGrid";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { UtilityBar } from "@/components/UtilityBar";
import {
  fetchAreaByPath,
  fetchAreaShapes,
  fetchAreasWithListings,
} from "@/lib/api/areas";
import { searchListings } from "@/lib/api/listings";
import { toCardView } from "@/lib/listing-view";

/**
 * صفحةُ المحافظة — المستوى الأولُ من شاشة الدخول.
 *
 * ═══ المخزونُ يحكم الفهرسة لا الوجود ═══
 *
 * MELK-0038: «ما فيه إعلانٌ يُولَّد ويُفهرَس؛ والفارغُ يُفتح لمن يزوره ولا
 * يدخل خريطةَ الموقع. صفحةٌ فارغة عقوبةُ محتوىً رقيقٍ على النطاق كلِّه».
 *
 * فالصفحةُ تُفتح دائماً لمن كتب العنوان — ولا تُفهرَس إلا إن حملت إعلاناً.
 * و`robots` هنا هو ما ينفّذ ذلك، لا غيابُ الصفحة.
 *
 * ═══ والعدُّ مُجمَّعٌ صعوداً ═══
 *
 * إعلانٌ في قريةٍ يُحسب لمركزها ولمحافظتها (MELK-0038)، فالمحافظةُ تحمل ما في
 * مراكزها. **وهو عدُّ صفحاتٍ لا مقياسُ منتج**: المقاييسُ تبقى على المركز
 * (MELK-0013 · MELK-0033).
 */
type Params = { params: Promise<{ gov: string }> };

async function load(gov: string) {
  const area = await fetchAreaByPath([gov]);
  if (!area || area.node.level !== 1) return null;

  const [shapes, counts, page] = await Promise.all([
    fetchAreaShapes({ parentId: area.node.id }),
    fetchAreasWithListings(undefined, area.node.id),
    searchListings({ areaId: area.node.id }),
  ]);
  const total = counts.reduce((sum, c) => sum + (c.listing_count ?? 0), 0);
  return { area, shapes, counts, page, total };
}

export async function generateMetadata({ params }: Params): Promise<Metadata> {
  const { gov } = await params;
  const data = await load(gov);
  if (!data) return { title: "لم تُوجد المحافظة — مِلْك" };

  const name = data.area.node.name_ar;
  return {
    title: `عقارات ${name} — مِلْك`,
    description:
      data.total > 0
        ? `${data.total} إعلاناً في ${name}، كلُّها من مُلّاكها. تصفَّح بالمركز، وقارِن بالسعر وتاريخِه.`
        : `مراكزُ ${name} على مِلْك. لا إعلاناتِ منشورةً بعد.`,
    // الفارغُ يُفتح ولا يُفهرَس — MELK-0038.
    robots: data.total > 0 ? undefined : { index: false, follow: true },
  };
}

export default async function GovernoratePage({ params }: Params) {
  const { gov } = await params;
  const data = await load(gov);
  if (!data) notFound();

  const { area, shapes, counts, page, total } = data;
  const name = area.node.name_ar;
  const byId = new Map(counts.map((c) => [c.id, c.listing_count ?? 0]));
  const stocked = area.children.filter((c) => (byId.get(c.id) ?? 0) > 0).length;

  return (
    <>
      <UtilityBar />
      <TopBar current="/listings" />

      <Band tone="mist">
        <nav aria-label="فتاتُ الخبز" className="mb-5 text-small text-muted">
          <a className="hover:text-title" href="/">مصر</a>
          <span className="mx-2 text-faint" aria-hidden="true">/</span>
          <span className="text-title">{name}</span>
        </nav>

        <h1 className="font-display text-display leading-tight text-title">
          عقارات <span className="text-brand-deep">{name}</span>
        </h1>
        <p className="mt-3 max-w-[62ch] text-body text-muted">
          {total > 0
            ? `${total} إعلاناً منشوراً في ${stocked} من ${area.children.length} مركزاً وقسماً. اختر مركزك من الخريطة أو القائمة.`
            : `لا إعلاناتِ منشورةً في ${name} بعد. والمراكزُ ${area.children.length} — اختر مركزك لتعرف حين يُنشر فيه.`}
        </p>
      </Band>

      {/* ═══ خريطةُ المراكز ═══
          مضلّعاتُ أبناءِ هذه العقدةِ وحدَها (36 ك.ب للمحافظة)، لا الطبقةُ كلُّها
          (1.4 م.ب). والنقرُ ينزل إلى صفحة المركز لا إلى ترشيحٍ في النتائج. */}
      {shapes.length ? (
        <Band tone="paper">
          <EgyptMap
            shapes={shapes}
            counts={counts}
            hrefs={Object.fromEntries(shapes.map((s) => [s.id, `/eg/${gov}/${s.slug}`]))}
            listTitle={`مراكزُ ${name} وأقسامُها`}
          />
        </Band>
      ) : null}

      {/* كلُّ المراكز نصّاً — الخريطةُ تُقرأ بالعين والقائمةُ بالزاحف وبمن لا
          يرى. والمركزُ الفارغُ رابطٌ أيضاً: صفحتُه تُفتح ولا تُفهرَس. */}
      <Band tone="mist">
        <h2 className="mb-5 font-display text-title text-title">
          كلُّ مراكز {name} وأقسامها
        </h2>
        <ul className="grid gap-x-6 gap-y-1 sm:grid-cols-2 lg:grid-cols-3">
          {area.children.map((child) => {
            const n = byId.get(child.id) ?? 0;
            return (
              <li key={child.id}>
                <a
                  className="flex items-baseline justify-between gap-3 border-b border-hair py-2.5 text-small text-title hover:text-brand-deep hover:no-underline"
                  href={`/eg/${gov}/${child.slug}`}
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

      {page && page.items.length ? (
        <Band tone="paper">
          <h2 className="mb-5 font-display text-title text-title">
            أحدثُ ما نُشر في {name}
          </h2>
          <ListingGrid listings={page.items.slice(0, 6).map(toCardView)} />
          <p className="mt-7">
            <a
              className="inline-flex min-h-11 items-center border border-edge px-6 text-small font-semibold text-title hover:border-shell hover:bg-shell hover:text-on-dark hover:no-underline"
              href={`/listings?area_id=${encodeURIComponent(area.node.id)}`}
            >
              كلُّ إعلانات {name}
            </a>
          </p>
        </Band>
      ) : null}

      <SiteFooter />
    </>
  );
}
