import type { Metadata } from "next";
import { ListingGrid } from "@/components/ListingGrid";
import { MarkazTiles } from "@/components/MarkazTiles";
import { SearchBand } from "@/components/SearchBand";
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

  return (
    <>
      <TopBar current="/" />
      <SearchBand purpose={purpose} markazOptions={SHARQIA_MARKAZ} />

      <main className="wrap">
        <section className="section">
          <div className="section__head">
            <h2 className="section__title">تصفَّح بالمركز</h2>
            <a className="section__more" href="/listings">
              كل الإعلانات ‹
            </a>
          </div>
          <MarkazTiles markazOptions={SHARQIA_MARKAZ} purpose={purpose} />
        </section>

        <section className="section">
          <div className="section__head">
            <h2 className="section__title">أحدث الإعلانات</h2>
            <span className="section__hint">
              مرتَّبة بالأحدث نشراً — لا ترتيبَ مدفوع ولا ترتيبَ بالاكتمال
            </span>
          </div>
          <ListingGrid listings={[]} />
        </section>

        <section className="section">
          <div className="section__head">
            <h2 className="section__title">لماذا مِلْك</h2>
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
      </main>

      <footer className="footer footer--wide">
        <span>مِلْك — سوق عقارات محافظة الشرقية</span>
        <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
      </footer>
    </>
  );
}
