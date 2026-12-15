import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";

/**
 * الفلترةُ على الغرض والمركز وحدهما (تذكرة 01 · §ت-11 · MELK-0011).
 * ونوعُ العقار ونطاقُ السعر لا يدخلان هذه الطبقة: §ت-11 تؤجّلهما إلى طبقة §ت-18،
 * وتُوسَّع الفلترةُ بمحرّكٍ معلن لا بإضافةِ حقلٍ كلما خطر.
 *
 * والغرضُ ليس حقلاً كبقية الحقول: المشتري والمستأجر شخصان مختلفان تماماً، فلكلٍّ
 * **عنوانُه** — رابطٌ يُعرض من الخادم ويُفهرَس، لا زرٌّ يحتاج جافاسكربت. وبغير ذلك
 * لا طريقَ لباحثٍ عن إيجار أصلاً.
 */
export function SearchFacets({
  purpose,
  markaz,
  markazOptions,
}: {
  purpose: Purpose;
  markaz: string | null;
  markazOptions: readonly string[];
}) {
  const markazChosen = markaz !== null && markaz !== "";

  return (
    <section className="panel" aria-label="مرشِّحات البحث">
      <p className="panel__crumb">
        الإعلانات <span style={{ color: "var(--faint)" }}>/</span>{" "}
        <span style={{ color: "var(--text)", fontWeight: 600 }}>تصفُّح</span>
      </p>
      <div className="facets">
        <div className="facets__purpose" role="group" aria-label="الغرض">
          {(["sale", "rent"] as const).map((option) => (
            <a
              key={option}
              href={`/?purpose=${option}`}
              className={
                option === purpose
                  ? "facet facet--purpose"
                  : "facet facet--purpose-idle"
              }
              aria-current={option === purpose ? "true" : undefined}
            >
              {purposeLabel(option)}
            </a>
          ))}
        </div>

        {markazChosen ? (
          <a href="/" className="facet facet--markaz">
            مركز {markaz} <span aria-hidden="true">✕</span>
            <span className="visually-hidden">أزل مرشِّح المركز</span>
          </a>
        ) : (
          <button
            type="button"
            className="facet facet--idle"
            disabled={markazOptions.length === 0}
          >
            {markazOptions.length === 0 ? "كل المراكز" : "اختر المركز"}
          </button>
        )}
      </div>
    </section>
  );
}
