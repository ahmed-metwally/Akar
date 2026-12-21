import type { Metadata } from "next";
import { CtaBand } from "@/components/CtaBand";
import { DoorGrid } from "@/components/DoorGrid";
import { Hero } from "@/components/Hero";
import { ListingGrid } from "@/components/ListingGrid";
import { searchListings } from "@/lib/api/listings";
import { fetchAreaChildren, fetchGovernorates } from "@/lib/api/areas";
import { toCardView } from "@/lib/listing-view";
import { Sidebar } from "@/components/Sidebar";
import { SiteFooter } from "@/components/SiteFooter";
import { TopBar } from "@/components/TopBar";
import { readPurpose } from "@/lib/display";
import { btnClass } from "@/components/Btn";

export async function generateMetadata({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}): Promise<Metadata> {
  const purpose = readPurpose((await searchParams).purpose);
  return { alternates: { canonical: purpose === "rent" ? "/?purpose=rent" : "/" } };
}

function one(value: string | string[] | undefined) {
  return Array.isArray(value) ? value[0] : value;
}

export default async function HomePage({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const purpose = readPurpose(params.purpose);
  const governorate = one(params.gov);

  // **التعاقبُ خادميّ**: اختيارُ المحافظة يُعيد الصفحةَ ومعها مراكزُها، فيعمل
  // بلا جافاسكربت. والتفصيل في `AreaPicker`.
  const [featured, governorates, markazes] = await Promise.all([
    // أبرزُ العقارات = الصفحةُ الأولى بالأحدث نشراً. ولا ترتيبَ مدفوع ولا
    // اختيارَ يدويّ: «أبرز» هنا وصفٌ للترتيب المعلن لا دعوى تمييز.
    searchListings({ purpose }),
    fetchGovernorates(),
    governorate ? fetchAreaChildren(governorate, "2") : Promise.resolve([]),
  ]);

  return (
    <>
      <TopBar current="/" />
      <Hero
        purpose={purpose}
        governorates={governorates}
        markazes={markazes}
        governorate={governorate}
      />

      {/* القائمةُ الجانبية تحت الواجهة لا بجوارها: الواجهةُ بعرض الشاشة. */}
      <div className="shell">
        <Sidebar current="/" />
        <main className="main">
          <div className="page">
            {/*
              الأبوابُ بعد صندوق البحث لا قبله: الباحثُ أكثرُ الزوّار، ونقرةٌ
              تفصله عن البحث خسارة. ومن جاء مالكاً أو مطوّراً يجد بابه هنا.
            */}
            <DoorGrid />

            <section className="section">
              <div className="section__head">
                <h2 className="section__title">أبرزُ العقارات</h2>
                <a className={btnClass("outline", "sm")} href="/listings">
                  مشاهدةُ المزيد
                </a>
              </div>
              <ListingGrid
                listings={(featured?.items ?? []).slice(0, 6).map(toCardView)}
                unavailable={featured === null}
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
        </main>
      </div>

      {/*
        الذيلُ خارج `.shell` لا داخل عمود المحتوى: يمتدّ تحت الصفحة كلِّها بما
        فيها القائمة الجانبية، وإلا بقي بجانبه فراغٌ بعرض القائمة.
      */}
      <SiteFooter />
    </>
  );
}
