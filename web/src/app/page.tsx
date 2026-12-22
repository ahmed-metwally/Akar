import type { Metadata } from "next";
import { DoorGrid } from "@/components/DoorGrid";
import { Hero } from "@/components/Hero";
import { ListingGrid } from "@/components/ListingGrid";
import { searchListings } from "@/lib/api/listings";
import { fetchAreaChildren, fetchGovernorates } from "@/lib/api/areas";
import { toCardView } from "@/lib/listing-view";
import { SiteFooter } from "@/components/SiteFooter";
import { PlaceRail, QuickChips } from "@/components/PlaceRail";
import { EgyptMap } from "@/components/EgyptMap";
import { fetchAreaShapes, fetchAreasWithListings } from "@/lib/api/areas";
import { Band, SectionHeading } from "@/components/Band";
import { TopBar } from "@/components/TopBar";
import { HomeIcon } from "@/components/icons";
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
  const [featured, governorates, markazes, stocked, govCounts, shapes] = await Promise.all([
    // أبرزُ العقارات = الصفحةُ الأولى بالأحدث نشراً. ولا ترتيبَ مدفوع ولا
    // اختيارَ يدويّ: «أبرز» هنا وصفٌ للترتيب المعلن لا دعوى تمييز.
    searchListings({ purpose }),
    fetchGovernorates(),
    governorate ? fetchAreaChildren(governorate, "2") : Promise.resolve([]),
    fetchAreasWithListings("2"),
    fetchAreasWithListings("1"),
    fetchAreaShapes(1),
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

      {/* ═══ شريطُ التصفُّح السريع ═══
          رقائقُ ترشيحٍ ثم دوائرُ أماكن — قسمان من رئيسية المرجع. والدوائرُ
          تُبنى من المخزون، فلا رابطَ يفتح على لا شيء. */}
      <Band tone="mist">
        <QuickChips />
        {stocked.length ? (
          <div className="mt-9">
            <p className="mb-4 flex items-center gap-3 text-micro font-bold tracking-[0.18em] text-gold-deep">
              <span className="h-px w-8 bg-current" aria-hidden="true" />
              تصفَّح بالمكان
            </p>
            <PlaceRail places={stocked.slice(0, 12)} />
          </div>
        ) : null}
      </Band>

      <Band tone="paper">
        <SectionHeading
          eyebrow="ابدأ من هنا"
          lead="ادخل من"
          accent="بابك"
          note="ثلاثةُ أبوابٍ لثلاثة أغراض — ولكلٍّ منها صفحتُه وقواعدُه."
        />
        <DoorGrid />
      </Band>

      <Band tone="light">
        <SectionHeading
          eyebrow="أحدثُ ما نُشر"
          lead="أبرزُ"
          accent="العقارات"
          note="مرتَّبةٌ بالأحدث نشراً — لا ترتيبَ مدفوع ولا اختيارَ يدويّ."
        />
        <ListingGrid
          listings={(featured?.items ?? []).slice(0, 6).map(toCardView)}
          unavailable={featured === null}
        />
        <div className="mt-9">
          <a className={btnClass("outline")} href="/listings">
            مشاهدةُ كلِّ العقارات
          </a>
        </div>
      </Band>

      {/* ═══ خريطةُ مصر ═══
          «أين المعروضُ في مصر؟» — سؤالٌ جوابُه بلدٌ في لقطةٍ واحدة. والتفصيل
          في `EgyptMap`: مضلّعاتُنا الرسميةُ لا خريطةٌ مُبلَّطة. */}
      {shapes.length ? (
        <Band tone="mist">
          <SectionHeading
            eyebrow="أين المعروض"
            lead="مصرُ على"
            accent="الخريطة"
            note="الحدودُ هي نفسُها التي يُرشَّح عليها البحث — فما تراه هنا هو ما يُرجعه الترشيح."
          />
          <EgyptMap shapes={shapes} counts={govCounts} />
        </Band>
      ) : null}

      <Band tone="paper">
        <SectionHeading
          eyebrow="ثلاثُ خطوات"
          lead="كيف تعمل"
          accent="المنصة"
          note="من إثبات الهوية إلى تاريخِ السعر — ما يحدث قبل أن يظهر الإعلان."
        />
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
              <span className="font-display text-display font-bold tabular-nums text-gold-deep">{step.n}</span>
              <h3 className="mt-2 font-display text-title text-title">{step.t}</h3>
              <p className="mt-2 text-small text-muted">{step.b}</p>
            </li>
          ))}
        </ol>
      </Band>

      {/* ═══ شريطُ الدعوة ═══

          كحليٌّ بحافّةٍ ذهبيةٍ من جهة البداية وأيقونةٍ مُطوَّقة — نسَقُ المرجع.
          وكان ذهبياً مصمتاً بعرض الشاشة: كتلةُ لونٍ ثقيلةٌ لا تُقرأ بطاقةً،
          والصفحةُ بعد تخفيف الكحليِّ تحتاج مرساةً واحدةً قبل الذيل لا لوحاً. */}
      <section className="w-full bg-paper">
        <div className="mx-auto max-w-[1180px] px-6 pb-16">
          <div className="flex flex-col items-start gap-7 border-s-4 border-gold bg-navy px-8 py-9 text-on-dark lg:flex-row lg:items-center lg:gap-10 lg:px-12">
            <span
              className="hidden size-16 shrink-0 items-center justify-center rounded-full border border-on-dark/30 text-gold-lift lg:flex"
              aria-hidden="true"
            >
              <HomeIcon size={28} />
            </span>

            <div className="min-w-0 flex-1">
              <p className="mb-2.5 flex items-center gap-3 text-micro font-bold tracking-[0.18em] text-gold-lift">
                <span className="h-px w-8 bg-current" aria-hidden="true" />
                للمُلّاك · اعرض بنفسك
              </p>
              <h2 className="font-display text-[1.75rem] leading-tight text-on-dark">
                عندك عقار؟ اعرضه بنفسك.
              </h2>
              <p className="mt-2 max-w-[62ch] text-small text-on-dark/80">
                المراجعةُ مجانية، والتحصيلُ بعد القبول لا قبله. ولا عمولةَ لأحدٍ
                على بيعك.
              </p>
            </div>

            <div className="flex shrink-0 flex-col items-start gap-3 sm:flex-row sm:items-center sm:gap-7">
              <a
                className="inline-flex min-h-12 items-center bg-gold px-8 text-small font-bold tracking-[0.1em] text-navy-deep hover:bg-gold-lift hover:no-underline"
                href="/owners"
              >
                ابدأ عرضَ عقارك
              </a>
              <a className="text-small font-semibold text-gold-lift hover:text-on-dark" href="/about">
                كيف يعمل العرض ←
              </a>
            </div>
          </div>
        </div>
      </section>

      {/*
        الذيلُ خارج `.shell` لا داخل عمود المحتوى: يمتدّ تحت الصفحة كلِّها بما
        فيها القائمة الجانبية، وإلا بقي بجانبه فراغٌ بعرض القائمة.
      */}
      <SiteFooter />
    </>
  );
}
