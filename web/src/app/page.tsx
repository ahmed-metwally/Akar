import type { Metadata } from "next";
import { DoorGrid } from "@/components/DoorGrid";
import { Hero } from "@/components/Hero";
import { ListingGrid } from "@/components/ListingGrid";
import { searchListings } from "@/lib/api/listings";
import { fetchAreaChildren, fetchGovernorates } from "@/lib/api/areas";
import { toCardView } from "@/lib/listing-view";
import { SiteFooter } from "@/components/SiteFooter";
import { Band, SectionHeading } from "@/components/Band";
import { TopBar } from "@/components/TopBar";
import { UtilityBar } from "@/components/UtilityBar";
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
      <UtilityBar />
      <TopBar current="/" />
      <Hero
        purpose={purpose}
        governorates={governorates}
        markazes={markazes}
        governorate={governorate}
      />

      {/* **الصفحةُ أشرطةٌ متناوبة** لا عمودٌ أبيضُ طويل: فاتحٌ ثم داكنٌ ثم
          فاتح. والتناوبُ يفصل الأقسامَ بغير عناوينَ ثقيلةٍ ولا خطوط — العينُ
          تعرف أنها انتقلت لأن الأرضيةَ تغيّرت. وهو إيقاعُ المرجع.

          والقائمةُ الجانبيةُ تسقط من الرئيسية: شريطٌ بعرض الشاشة لا يقبل عموداً
          بجانبه، وهي باقيةٌ في صفحات النتائج حيث تنفع. */}

      <Band tone="light">
        <SectionHeading lead="ادخل من" accent="بابك" />
        <DoorGrid />
      </Band>

      <Band tone="paper">
        <SectionHeading lead="أبرزُ" accent="العقارات" />
        <ListingGrid
          listings={(featured?.items ?? []).slice(0, 6).map(toCardView)}
          unavailable={featured === null}
        />
        <p className="mt-6 text-center text-small text-muted">
          مرتَّبة بالأحدث نشراً — لا ترتيبَ مدفوع ولا ترتيبَ بالاكتمال.
        </p>
        <div className="mt-8 text-center">
          <a className={btnClass("outline")} href="/listings">
            مشاهدةُ كلِّ العقارات
          </a>
        </div>
      </Band>

      <Band tone="dark">
        <SectionHeading lead="كيف تعمل" accent="المنصة" tone="dark" />
        <ol className="grid gap-6 md:grid-cols-3">
          {[
            {
              n: "1",
              t: "المالك يثبت هويته",
              b: "بطاقةٌ وتحقّقٌ حيّ. والمستنداتُ محفوظةٌ مشفّرة، لا يراها إلا المراجِع المسمّى، وكلُّ قراءةٍ لها تُسجَّل.",
            },
            {
              n: "2",
              t: "إثباتُ الملكية يُراجَع",
              b: "مستندٌ أساسيٌّ وملكيةُ عدّاد، يُطابَق اسمُهما آلياً حيث يَصحّ، ويحكم فيما عداه إنسانٌ يكتب القاعدة التي حكم بها.",
            },
            {
              n: "3",
              t: "تاريخُ السعر يبقى",
              b: "وقائعُ مُلاحَظة بتواريخها على العقار نفسه، تُقرأ عبر إعلاناتٍ متعاقبة على الوحدة — لا سعرَ إعلانٍ واحدٍ معزول.",
            },
          ].map((step) => (
            <li key={step.n} className="border-t-2 border-gold pt-5">
              {/* الرقمُ ذهبيٌّ كبيرٌ بلا دائرةٍ حوله: الدائرةُ تُضيف شكلاً ولا
                  تُضيف معنى، والخيطُ الذهبيُّ فوقه يكفي للترقيم البصري. */}
              <span className="font-display text-display font-bold tabular-nums text-gold">{step.n}</span>
              <h3 className="mt-2 font-display text-title text-on-dark">{step.t}</h3>
              <p className="mt-2 text-small text-on-dark/70">{step.b}</p>
            </li>
          ))}
        </ol>
      </Band>

      {/* شريطُ الدعوة ذهبيٌّ مصمتٌ قبل الذيل — وهو آخرُ ما تقع عليه العين. */}
      <Band tone="gold" className="text-center">
        <h2 className="font-display text-display text-navy-deep">
          عندك عقار؟ اعرضه بنفسك.
        </h2>
        <p className="mx-auto mt-3 max-w-[60ch] text-body text-navy-deep/80">
          المراجعةُ مجانية، والتحصيلُ بعد القبول لا قبله. ولا عمولةَ لأحدٍ على
          بيعك.
        </p>
        <div className="mt-7">
          <a
            className="inline-flex min-h-12 items-center rounded-card border-2 border-navy-deep px-8 text-body font-semibold text-navy-deep hover:bg-navy-deep hover:text-gold hover:no-underline"
            href="/owners"
          >
            ابدأ عرضَ عقارك
          </a>
        </div>
      </Band>

      {/*
        الذيلُ خارج `.shell` لا داخل عمود المحتوى: يمتدّ تحت الصفحة كلِّها بما
        فيها القائمة الجانبية، وإلا بقي بجانبه فراغٌ بعرض القائمة.
      */}
      <SiteFooter />
    </>
  );
}
