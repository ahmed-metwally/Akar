import type { Metadata } from "next";
import { DoorGrid } from "@/components/DoorGrid";
import { HowItWorks } from "@/components/HowItWorks";
import { AreaRail } from "@/components/AreaRail";
import { IntelBand } from "@/components/IntelBand";
import { ListingGrid } from "@/components/ListingGrid";
import { MarketIntel } from "@/components/MarketIntel";
import { searchListings } from "@/lib/api/listings";
import { toCardView } from "@/lib/listing-view";
import { StatusTracker } from "@/components/StatusTracker";
import { BoltIcon, ChevronIcon, HomeIcon, SealIcon, ShieldIcon } from "@/components/icons";
import { Hero } from "@/components/Hero";
import { SiteFooter } from "@/components/SiteFooter";
import { EgyptMap } from "@/components/EgyptMap";
import type { AreaNode } from "@/lib/api/areas";
import {
  fetchAreaChildren,
  fetchAreaShapes,
  fetchAreasWithListings,
  fetchGovernorates,
} from "@/lib/api/areas";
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

  // **ومراكزُ مصر كلُّها تُجلب هنا، لا مراكزُ المحافظة المختارة.** نموذجُ
  // الرئيسية يُرسل إلى `/listings`، فلا تعود إليها `gov` قطّ — وجلبُ أبناءِ
  // المختارة كان يُرجع فارغاً دائماً، فتبقى منسدلةُ المركز معطَّلةً أبداً.
  // والطبقةُ كلُّها 380 عقدةً باسمٍ ومعرّف: بضعةُ كيلوبايتات، والتعاقبُ بعدها
  // في المتصفّح بلا دورة. والتفصيل في `AreaPicker`.
  // **وعيّنةُ الإعلانات تُجلب مع الباقي في موجةٍ واحدة**، لا بعدها: نداءٌ
  // متسلسلٌ يُضيف دورتَه كاملةً إلى زمن أولِ بايت، والرئيسيةُ تُصيَّر من
  // الخادم (MELK-0029).
  const [governorates, allMarkazes, govCounts, shapes, sample] = await Promise.all([
    fetchGovernorates(),
    fetchAreaChildren(undefined, "2"),
    fetchAreasWithListings("1"),
    fetchAreaShapes({ level: 1 }),
    searchListings({ purpose, sort: "newest" }),
  ]);

  // **والعيّنةُ من البوّابة لا مصفوفةٌ مكتوبة.** الرئيسيةُ كانت تعرض أبواباً
  // وخريطةً ولا إعلاناً واحداً — فأولُ ما يراه الزائرُ شرحٌ لا سوق. وستٌّ
  // تكفي: الصفُّ يُقرأ بلمحة، والبقيةُ خلف «كلُّ المعروض».
  const sampleCards = (sample?.items ?? []).slice(0, 6).map(toCardView);

  const markazesByGov: Record<string, AreaNode[]> = {};
  for (const m of allMarkazes) {
    if (!m.parent_id) continue;
    (markazesByGov[m.parent_id] ??= []).push(m);
  }
  // وما يُصيّره الخادمُ ابتداءً: مراكزُ المختارة إن كانت، وإلا فارغ — فيُطابق
  // ما قبل الترطيب ما بعده.
  const markazes = governorate ? (markazesByGov[governorate] ?? []) : [];

  return (
    <>
      <UtilityBar />
      <TopBar current="/" />
      <Hero
        purpose={purpose}
        governorates={governorates}
        markazes={markazes}
        markazesByGov={markazesByGov}
        governorate={governorate}
      />

      {/* **الصفحةُ أشرطةٌ متناوبة** لا عمودٌ أبيضُ طويل: فاتحٌ ثم داكنٌ ثم
          فاتح. والتناوبُ يفصل الأقسامَ بغير عناوينَ ثقيلةٍ ولا خطوط — العينُ
          تعرف أنها انتقلت لأن الأرضيةَ تغيّرت. وهو إيقاعُ المرجع.

          والقائمةُ الجانبيةُ تسقط من الرئيسية: شريطٌ بعرض الشاشة لا يقبل عموداً
          بجانبه، وهي باقيةٌ في صفحات النتائج حيث تنفع. */}

      <Band tone="paper" className="relative overflow-hidden">
        {/* ═══ زينةُ القسم ═══
            الهاتفُ والعمارةُ من نموذج مالك المنتج: `alt` فارغٌ و`aria-hidden`
            لأنها لا تقول شيئاً لا يقوله النصُّ بجوارها. وتختفي دون `xl`:
            البطاقاتُ تحتاج العرضَ كلَّه هناك، والزينةُ أولُ ما يُضحّى به.
            وحافّتُها متلاشيةٌ في الملفّ نفسِه (قناعُ شفافيةٍ مخبوز) فلا يظهر
            قطعٌ حادٌّ حيث تلتقي البطاقات. */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute bottom-0 left-0 hidden h-[88%] select-none xl:block"
        >
          <img src="/doors.webp" alt="" width={478} height={810} className="h-full w-auto" />
          {/* مربّعُ الأيقونة الطافي — العنصرُ الوحيدُ المتحرّك في القسم. وموضعُه
              **بالنسبة إلى الصورة لا إلى الشريط**: في النموذج يقف خارج حافّتها
              بقليل، فلو قيس إلى الشريط لانزلق داخلَها كلّما ضاقت الشاشة. */}
          <span className="absolute top-[1%] left-[96%] grid size-16 place-items-center rounded-[18px] bg-brand-deep text-on-dark shadow-[0_16px_34px_-14px_rgb(67_13_76/0.7)] motion-safe:animate-bob">
            <HomeIcon size={30} />
          </span>
        </div>

        <div className="relative xl:max-w-[64%]">
          <SectionHeading
            eyebrow="ابدأ من هنا"
            lead="ادخل من"
            accent="بابك"
            note="ثلاثةُ أبوابٍ لثلاثة أغراض — ولكلٍّ منها صفحتُه وقواعدُه."
          />
        </div>
        <DoorGrid />
      </Band>

      {/* ═══ خريطةُ مصر ═══
          «أين المعروضُ في مصر؟» — سؤالٌ جوابُه بلدٌ في لقطةٍ واحدة. والتفصيل
          في `EgyptMap`: مضلّعاتُنا الرسميةُ لا خريطةٌ مُبلَّطة. */}
      {shapes.length ? (
        <Band tone="mist" className="overflow-hidden">
          {/* ترويسةُ القسم على نموذج مالك المنتج: صورةُ الأفق يساراً تنزف إلى
              حافّة الشاشة، والعنوانُ يميناً داخلَ صندوق المحتوى. وتنطوي إلى
              عمودٍ واحدٍ دون lg — صورةٌ بهذه النسبة (1:4.8) لا تُقرأ في نصف
              شاشةِ هاتف. */}
          <div className="grid items-center gap-7 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.55fr)]">
            <div>
              <SectionHeading
                eyebrow="أين المعروض"
                lead="مصرُ على"
                accent="الخريطة"
                note="الحدودُ هي نفسُها التي يُرشَّح عليها البحث — فما تراه هنا هو ما يُرجعه الترشيح."
              />
            </div>
            <img
              src="/skyline.webp"
              alt=""
              aria-hidden="true"
              width={985}
              height={207}
              className="map__skyline order-first h-auto w-full select-none rounded-[20px] lg:order-none"
            />
          </div>

          <EgyptMap
            shapes={shapes}
            counts={govCounts}
            hrefs={Object.fromEntries(shapes.map((s) => [s.id, `/eg/${s.slug}`]))}
            listTitle="أكثرُ المحافظات محتوى"
          />

          {/* ═══ شريطُ الفعل ═══
              من النموذج: الزرُّ في جهة البداية، والبراهينُ الثلاثةُ بعده
              مفصولةً بخيوط. والبراهينُ **لا تُنقر** فليست روابط. */}
          <div className="mt-7 flex flex-wrap items-center gap-x-6 gap-y-4 rounded-[18px] bg-paper px-5 py-4 shadow-[0_18px_44px_-30px_rgb(17_24_39/0.45)]">
            <a
              href="/listings"
              className="inline-flex items-center gap-2 rounded-full bg-brand-deep px-6 py-3 font-semibold text-on-dark no-underline transition-colors duration-150 hover:bg-brand hover:no-underline"
            >
              ابدأ الآن
              <ChevronIcon size={15} flipped />
            </a>
            <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 text-small font-semibold text-ink">
              {[
                { icon: <HomeIcon size={19} />, text: "تجربةٌ سهلة" },
                { icon: <BoltIcon size={19} />, text: "بحثٌ سريع" },
                { icon: <ShieldIcon size={19} />, text: "بياناتٌ موثوقة" },
              ].map((claim, i) => (
                <li key={claim.text} className="flex items-center gap-2.5">
                  {i > 0 ? (
                    <span className="me-2.5 h-5 w-px bg-hair" aria-hidden="true" />
                  ) : null}
                  <span className="text-brand-deep" aria-hidden="true">{claim.icon}</span>
                  {claim.text}
                </li>
              ))}
            </ul>
          </div>
        </Band>
      ) : null}

      <Band tone="paper" className="overflow-hidden">
        {/* ترويسةٌ كترويسة قسم الخريطة: الرسمُ يساراً ينزف إلى حافّة الشاشة،
            والعنوانُ يمينَه داخلَ صندوق المحتوى. */}
        <div className="grid items-center gap-7 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
          <div>
            <SectionHeading
              eyebrow="عمليةٌ سهلةٌ ومضمونة"
              lead="كيف تعمل"
              accent="المنصة؟"
              note="من تسجيل المالك إلى إعلانٍ موثوقٍ وتواصلٍ مباشر."
            />
          </div>
          <img
            src="/howitworks.webp"
            alt=""
            aria-hidden="true"
            width={735}
            height={282}
            className="map__skyline order-first h-auto w-full select-none rounded-[20px] lg:order-none"
          />
        </div>

        <HowItWorks />
      </Band>

      {/* ═══ متابعةُ حالة العقار ═══
          الخطواتُ الثمانُ فوق تقول **ما يحدث**، وهذه تقول **كيف يراه المالك**.
          وهي أهمُّ ما تبيعه منصةُ مراجعة: أن تعرف أين وصل ورقُك بلا أن تسأل. */}
      <Band tone="mist">
        <div className="grid items-center gap-10 lg:grid-cols-[1fr_1.1fr]">
          <div>
            <SectionHeading
              eyebrow="شفافيةٌ كاملة"
              lead="تابِع حالةَ"
              accent="عقارك"
              note="كلُّ خطوةٍ بتاريخها: تعرف أين وصل إعلانُك، ولماذا توقّف إن توقّف — بلا مكالمةٍ ولا وساطة."
            />
            <ul className="grid gap-4">
              {[
                { t: "لا تنتظر مكالمة", b: "الحالةُ معروضةٌ لحظةً بلحظة، ولا تحتاج أن تسأل أحداً عنها." },
                { t: "سببُ الرفض مكتوب", b: "يكتب المراجِعُ القاعدةَ التي حكم بها — فتعرف ما تُصلحه بالضبط." },
                { t: "وسجلٌّ لا يُمحى", b: "كلُّ تغيُّرِ سعرٍ وكلُّ موافقةٍ محفوظةٌ بتاريخها على العقار نفسِه." },
              ].map((f) => (
                <li key={f.t} className="flex items-start gap-3">
                  <span className="mt-1 shrink-0 text-brand" aria-hidden="true">
                    <SealIcon size={20} />
                  </span>
                  <span>
                    <span className="block font-display font-bold text-title">{f.t}</span>
                    <span className="block text-small text-muted">{f.b}</span>
                  </span>
                </li>
              ))}
            </ul>
          </div>

          <StatusTracker />
        </div>
      </Band>

      {/* ═══ عيّنةٌ من المعروض ═══
          **حيّةٌ من البوّابة**: بطاقاتٌ لإعلاناتٍ قائمةٍ الآن، لا نموذجٌ
          مكتوب. وتختفي كلُّها إن لم تُجب البوّابةُ أو لم يكن معروضٌ بعد —
          صفٌّ فارغٌ على الرئيسية يقول «لا سوقَ هنا» وهو ليس ما يقوله الانقطاع. */}
      {sampleCards.length ? (
        <Band tone="paper">
          <SectionHeading
            eyebrow="المعروضُ الآن"
            lead="أحدثُ ما"
            accent="نُشر"
            note="إعلاناتٌ قائمةٌ هذه اللحظة — وكلُّها عدّى بوّابةَ التحقّق نفسَها."
          />
          <ListingGrid listings={sampleCards} />
          <div className="mt-7 text-center">
            <a className="arearail__more" href="/listings">
              كلُّ المعروض
            </a>
          </div>
        </Band>
      ) : null}

      {/* ═══ المناطق ═══
          العددُ محسوبٌ من `areas/with-listings`، والعقدةُ بلا إعلانٍ تسقط —
          بابٌ يقود إلى صفحةٍ خاوية أسوأُ من بابٍ غيرِ معروض. */}
      {govCounts.length ? (
        <Band tone="mist">
          <SectionHeading
            eyebrow="أين تبحث"
            lead="المناطقُ"
            accent="الأكثرُ عرضاً"
            note="العددُ محسوبٌ من المنشور الآن، لا رقمٌ مكتوب."
          />
          <AreaRail areas={govCounts} />
        </Band>
      ) : null}

      {/* ═══ MELK Intelligence ═══
          قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦): من أقوى عناصر الرئيسية، ومدخلٌ
          إلى منتجٍ مستقلّ — لا ذيلٌ ولا قسمٌ ملحق. */}
      <IntelBand />
      <Band tone="paper">
        <MarketIntel />
      </Band>

      <SiteFooter />
    </>
  );
}
