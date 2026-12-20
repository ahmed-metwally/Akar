import type { Metadata } from "next";
import { CtaBand } from "@/components/CtaBand";
import { Doors } from "@/components/Doors";
import { Hero } from "@/components/Hero";
import { ListingGrid } from "@/components/ListingGrid";
import { searchListings } from "@/lib/api/listings";
import { toCardView } from "@/lib/listing-view";
import { Sidebar } from "@/components/Sidebar";
import { TopBar } from "@/components/TopBar";
import { readPurpose } from "@/lib/display";
import { SHARQIA_MARKAZ } from "@/lib/markaz";

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  return { alternates: { canonical: purpose === "rent" ? "/?purpose=rent" : "/" } };
}

export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const purpose = readPurpose((await searchParams).purpose);
  // أبرزُ العقارات = الصفحةُ الأولى بالأحدث نشراً. ولا ترتيبَ مدفوع ولا اختيارَ
  // يدويّ: «أبرز» هنا وصفٌ للترتيب المعلن لا دعوى تمييز.
  const featured = await searchListings({ purpose });

  return (
    <>
      <TopBar current="/" />
      <Hero purpose={purpose} markazOptions={SHARQIA_MARKAZ} />

      {/*
        الأبوابُ الأربعة فوق المحتوى لا بدلاً منه (#157 · MELK-0037).

        **والصفحةُ الأولى تبقى حاملةً لمحتوى.** الطلبُ يُشترى بالتسويق، فكلُّ زائرٍ
        مدفوعُ الثمن — وصفحةٌ أولى بلا إعلانٍ واحد تكلّف نقرةً زائدةً يدفعها
        الباحثُ (وهو أكثرُ الجماهير عدداً)، وتُضعف أقوى سطحٍ للفهرسة في منتجٍ
        تقوم خطّتُه على صفحةٍ لكل موضع (#138).

        فمن عرف بابَه دخله في نقرة، ومن جاء من محرك بحثٍ وجد محتوىً لا قائمةَ
        اختيارات.
      */}
      <div className="shell shell--doors">
        <Doors />
      </div>

      {/* القائمةُ الجانبية تحت الواجهة لا بجوارها: الواجهةُ بعرض الشاشة. */}
      <div className="shell">
        <Sidebar current="/" purpose={purpose} markazOptions={SHARQIA_MARKAZ} />
        <main className="main">
          <div className="page">
            <section className="section">
              <div className="section__head">
                <h2 className="section__title">أبرزُ العقارات</h2>
                <a className="btn btn--outline btn--sm" href="/listings">
                  مشاهدةُ المزيد
                </a>
              </div>
              <ListingGrid
                listings={(featured.state === "ok" ? featured.data.items : [])
                  .slice(0, 6)
                  .map(toCardView)}
                unavailable={featured.state === "unavailable"}
                rejected={featured.state === "rejected"}
              />
              <p className="section__hint" style={{ marginTop: 12 }}>
                مرتَّبة بالأحدث نشراً — لا ترتيبَ مدفوع ولا ترتيبَ بالاكتمال.
              </p>
            </section>

            <section className="section">
              <div className="section__head">
                <h2 className="section__title">كيف تعمل المنصة</h2>
              </div>
              <div className="grid grid--3">
                <article className="card card--step">
                  <div className="card__step-num">١</div>
                  <h3 className="card__title">المالك يثبت هويته</h3>
                  <p className="card__body">
                    بطاقةٌ وتحقّقٌ حيّ. والمستنداتُ محفوظةٌ مشفّرة، لا يراها إلا
                    المراجِع المسمّى، وكلُّ قراءةٍ لها تُسجَّل.
                  </p>
                </article>
                <article className="card card--step">
                  <div className="card__step-num">٢</div>
                  <h3 className="card__title">إثباتُ الملكية يُراجَع</h3>
                  <p className="card__body">
                    مستندٌ أساسيٌّ وملكيةُ عدّاد، يُطابَق اسمُهما آلياً حيث يَصحّ،
                    ويحكم فيما عداه إنسانٌ يكتب القاعدة التي حكم بها.
                  </p>
                </article>
                <article className="card card--step">
                  <div className="card__step-num">٣</div>
                  <h3 className="card__title">تاريخُ السعر يبقى</h3>
                  <p className="card__body">
                    وقائعُ مُلاحَظة بتواريخها على العقار نفسه، تُقرأ عبر إعلاناتٍ
                    متعاقبة على الوحدة — لا سعرَ إعلانٍ واحدٍ معزول.
                  </p>
                </article>
              </div>
            </section>

            <CtaBand />
          </div>

          <footer className="footer">
            <span>مِلْك — سوق عقارات محافظة الشرقية</span>
            <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
          </footer>
        </main>
      </div>
    </>
  );
}
