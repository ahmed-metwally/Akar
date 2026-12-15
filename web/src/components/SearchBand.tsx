import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";

/**
 * بانرُ البحث: الفعلُ الأول للصفحة.
 *
 * والغرضُ مفتاحٌ لا حقلٌ كبقية الحقول (§ت-11) — تبويبان لكلٍّ منهما **عنوانُه**،
 * فيُعرضان من الخادم ويُفهرَسان، ولا يحتاج الباحثُ عن إيجار جافاسكربت ليصل.
 * والمرشِّحُ الثاني والأخير في هذه الطبقة هو المركز: نوعُ العقار ونطاقُ السعر
 * مؤجَّلان إلى طبقة §ت-18.
 */
export function SearchBand({
  purpose,
  markazOptions,
}: {
  purpose: Purpose;
  markazOptions: readonly string[];
}) {
  return (
    <section className="band">
      <div className="band__inner">
        <h1 className="band__title">ابحث عن بيتك من صاحبه</h1>
        <p className="band__lead">
          إعلاناتُ ملّاكٍ في محافظة الشرقية، كلٌّ منها مرّ ببوّابة إثبات ملكيةٍ
          يراجعها إنسان. بلا سمسارٍ وبلا عمولة.
        </p>

        <div className="searchbox">
          <div className="searchbox__tabs" role="group" aria-label="الغرض">
            {(["sale", "rent"] as const).map((option) => (
              <a
                key={option}
                href={`/?purpose=${option}`}
                className={
                  option === purpose
                    ? "searchbox__tab searchbox__tab--current"
                    : "searchbox__tab"
                }
                aria-current={option === purpose ? "true" : undefined}
              >
                {purposeLabel(option)}
              </a>
            ))}
          </div>

          <form className="searchbox__form" action="/listings" method="get">
            <input type="hidden" name="purpose" value={purpose} />
            <div className="searchbox__field">
              <label className="visually-hidden" htmlFor="band-markaz">
                المركز
              </label>
              <select id="band-markaz" name="markaz" className="select select--lg" defaultValue="">
                <option value="">كل مراكز الشرقية</option>
                {markazOptions.map((markaz) => (
                  <option key={markaz} value={markaz}>
                    {markaz}
                  </option>
                ))}
              </select>
            </div>
            <button type="submit" className="btn btn--lg">
              ابحث
            </button>
          </form>

          <p className="searchbox__note">
            التصفيةُ بالغرض والمركز الآن. نوعُ العقار ونطاقُ السعر يُفتحان حين
            يتجاوز عددُ النتائج ما يستعرضه الباحث في جلسةٍ واحدة.
          </p>
        </div>
      </div>
    </section>
  );
}
