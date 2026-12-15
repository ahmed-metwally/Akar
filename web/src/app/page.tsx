import type { Metadata } from "next";
import { AppShell } from "@/components/AppShell";
import { ListingGrid } from "@/components/ListingGrid";
import { purposeLabel, readPurpose } from "@/lib/display";

// الواجهة. وصفوفُ الإعلانات تأتي من تذكرة 01 (نقاط قراءة الإعلانات على الـ
// Gateway)، وحتى تُبنى تُعرض حالةُ «لا نتائج» الحقيقية لا إعلاناتٌ مُلفَّقة.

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
    <AppShell current="/" purpose={purpose} markazOptions={[]} crumb="الواجهة">
      <section className="hero">
        <h1 className="hero__title">
          العقار <em>من صاحبه</em> إلى صاحبه
        </h1>
        <p className="hero__lead">
          إعلاناتٌ ينشرها ملّاكُها في محافظة الشرقية، كلٌّ منها مرّ ببوّابة إثبات
          ملكيةٍ يراجعها إنسان. والتواصلُ داخل المنصة، بلا سمسارٍ وبلا عمولة.
        </p>

        <form className="searchcard" action="/listings" method="get">
          <div className="searchcard__row">
            <div className="field">
              <span className="field__label">الغرض</span>
              <div className="segmented">
                {(["sale", "rent"] as const).map((option) => (
                  <a
                    key={option}
                    href={`/?purpose=${option}`}
                    className={
                      option === purpose
                        ? "segmented__option segmented__option--current"
                        : "segmented__option"
                    }
                    aria-current={option === purpose ? "true" : undefined}
                  >
                    {purposeLabel(option)}
                  </a>
                ))}
              </div>
              <input type="hidden" name="purpose" value={purpose} />
            </div>

            <div className="field" style={{ flex: "1 1 240px" }}>
              <label className="field__label" htmlFor="home-markaz">
                المركز
              </label>
              <select id="home-markaz" name="markaz" className="select" disabled defaultValue="">
                <option value="">كل مراكز الشرقية</option>
              </select>
            </div>

            <button type="submit" className="btn">
              اعرض الإعلانات
            </button>
          </div>
        </form>
      </section>

      <section className="section">
        <div className="section__head">
          <h2 className="section__title">كيف تعمل المنصة</h2>
          <p className="section__hint">بوّابةٌ واحدة قبل أي إعلان منشور</p>
        </div>
        <div className="grid grid--3">
          <article className="card card--step">
            <div className="card__step-num">١</div>
            <h3 className="card__title">المالك يثبت هويته</h3>
            <p className="card__body">
              بطاقةٌ وتحقّقٌ حيّ. والمستنداتُ محفوظةٌ مشفّرة، لا يراها إلا المراجِع
              المسمّى، وكلُّ قراءةٍ لها تُسجَّل.
            </p>
          </article>
          <article className="card card--step">
            <div className="card__step-num">٢</div>
            <h3 className="card__title">إثباتُ الملكية يُراجَع</h3>
            <p className="card__body">
              مستندٌ أساسيٌّ وملكيةُ عدّاد، يُطابَق اسمُهما آلياً حيث يَصحّ، ويحكم
              فيما عداه إنسانٌ يكتب القاعدة التي حكم بها.
            </p>
          </article>
          <article className="card card--step">
            <div className="card__step-num">٣</div>
            <h3 className="card__title">الإعلان يُنشر</h3>
            <p className="card__body">
              وتاريخُ سعر العقار يُفتح ويبقى: وقائعُ مُلاحَظة بتواريخها، تُقرأ عبر
              إعلاناتٍ متعاقبة على نفس الوحدة.
            </p>
          </article>
        </div>
      </section>

      <section className="section">
        <div className="section__head">
          <h2 className="section__title">أحدث الإعلانات</h2>
          <p className="section__hint">مرتَّبة بالأحدث نشراً — لا ترتيبَ مدفوع</p>
        </div>
        <ListingGrid listings={[]} />
      </section>
    </AppShell>
  );
}
