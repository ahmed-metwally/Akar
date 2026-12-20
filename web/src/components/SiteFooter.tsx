import { SHARQIA_MARKAZ } from "@/lib/markaz";

/**
 * ذيلُ الموقع.
 *
 * بُني على شكل ذيول منصات العقار المصرية، **ومُكيَّفٌ لا منسوخ**. وما حُذف
 * أهمُّ ممّا بقي:
 *
 * - **لا عمودَ كمبوندات ولا مطوّرين**: سوقُنا مخزونٌ ثانوي في الشرقية، ولا
 *   كمبوندَ ولا مطوّرَ على المنصة اليوم. وعمودٌ تملؤه أسماءٌ لا تخصّنا زينةٌ
 *   تكذب.
 * - **ولا شارات متاجر التطبيقات**: لا تطبيقَ بعد (MELK-0029 أجّل فلاتر).
 *   وشارةٌ لا تَنقر وعدٌ لا يُوفى.
 * - **ولا أيقونات تواصلٍ اجتماعي**: لا حساباتٍ بعد، وأيقونةٌ ميتة أسوأ من
 *   غيابها.
 * - **ولا «الأكثر بحثاً»**: لا بياناتِ بحثٍ بعد، والعبارةُ دعوى لا تسمية.
 *   وما يحلّ محلَّها روابطُ تصفُّحٍ حقيقية تُولَّد من المراكز نفسها.
 *
 * وتعود هذه الأعمدةُ حين تصير حقيقية.
 */
const FEATURED = ["الزقازيق", "أبوكبير", "بلبيس", "منيا القمح", "ههيا", "فاقوس"] as const;

export function SiteFooter() {
  return (
    <footer className="sitefoot">
      <div className="sitefoot__inner sitefoot__cols">
        <section className="sitefoot__col">
          <h2 className="sitefoot__head">تصفَّح بالمركز</h2>
          <ul className="sitefoot__list">
            {SHARQIA_MARKAZ.slice(0, 8).map((m) => (
              <li key={m}>
                <a href={`/listings?markaz=${encodeURIComponent(m)}`}>{m}</a>
              </li>
            ))}
          </ul>
        </section>

        <section className="sitefoot__col">
          <h2 className="sitefoot__head">للبيع</h2>
          <ul className="sitefoot__list">
            {FEATURED.map((m) => (
              <li key={m}>
                <a href={`/listings?purpose=sale&markaz=${encodeURIComponent(m)}`}>
                  عقاراتٌ للبيع في {m}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="sitefoot__col">
          <h2 className="sitefoot__head">للإيجار</h2>
          <ul className="sitefoot__list">
            {FEATURED.map((m) => (
              <li key={m}>
                <a href={`/listings?purpose=rent&markaz=${encodeURIComponent(m)}`}>
                  عقاراتٌ للإيجار في {m}
                </a>
              </li>
            ))}
          </ul>
        </section>

        <section className="sitefoot__col">
          <h2 className="sitefoot__head">المنصّة</h2>
          <ul className="sitefoot__list">
            <li><a href="/about">عن مِلْك</a></li>
            <li><a href="/services">خدماتنا</a></li>
            <li><a href="/blog">المدوّنة</a></li>
            <li><a href="/contact">تواصل معنا</a></li>
            <li><a href="/saved">بحثي المحفوظ</a></li>
            <li><a href="/account">الدخول والتسجيل</a></li>
          </ul>
        </section>
      </div>

      <div className="sitefoot__bar">
        <div className="sitefoot__inner sitefoot__barrow">
          <span className="sitefoot__brand">مِلْك — سوق عقارات محافظة الشرقية</span>
          <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
        </div>
      </div>
    </footer>
  );
}
