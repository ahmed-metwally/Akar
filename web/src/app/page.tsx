import type { Metadata } from "next";
import { DoorGrid } from "@/components/DoorGrid";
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
  const [governorates, allMarkazes, govCounts, shapes] = await Promise.all([
    fetchGovernorates(),
    fetchAreaChildren(undefined, "2"),
    fetchAreasWithListings("1"),
    fetchAreaShapes({ level: 1 }),
  ]);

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

      <Band tone="paper">
        <SectionHeading
          eyebrow="ابدأ من هنا"
          lead="ادخل من"
          accent="بابك"
          note="ثلاثةُ أبوابٍ لثلاثة أغراض — ولكلٍّ منها صفحتُه وقواعدُه."
        />
        <DoorGrid />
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
          <EgyptMap
            shapes={shapes}
            counts={govCounts}
            hrefFor={(s) => `/eg/${s.slug}`}
            listTitle="أكثرُ المحافظات مخزوناً"
          />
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
            <li key={step.n} className="border-t-2 border-brand pt-5">
              {/* الرقمُ ذهبيٌّ كبيرٌ بلا دائرةٍ حوله: الدائرةُ تُضيف شكلاً ولا
                  تُضيف معنى، والخيطُ الذهبيُّ فوقه يكفي للترقيم البصري. */}
              <span className="font-display text-display font-bold tabular-nums text-brand-deep">{step.n}</span>
              <h3 className="mt-2 font-display text-title text-title">{step.t}</h3>
              <p className="mt-2 text-small text-muted">{step.b}</p>
            </li>
          ))}
        </ol>
      </Band>

      <SiteFooter />
    </>
  );
}
