import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";

/**
 * الفلترةُ على الغرض والمركز وحدهما (تذكرة 01 · §ت-11 · ADR 0011).
 * ونوعُ العقار ونطاقُ السعر لا يدخلان هذه الطبقة: §ت-11 تؤجّلهما إلى طبقة §ت-18،
 * وتُوسَّع الفلترةُ بمحرّكٍ معلن لا بإضافةِ حقلٍ كلما خطر.
 *
 * والغرضُ ليس حقلاً كبقية الحقول: المشتري والمستأجر شخصان مختلفان تماماً.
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
        <button type="button" className="facet facet--purpose">
          {purposeLabel(purpose)}
        </button>

        {markazChosen ? (
          <button type="button" className="facet facet--markaz">
            مركز {markaz} <span aria-hidden="true">✕</span>
            <span style={{ position: "absolute", left: "-9999px" }}>
              أزل مرشِّح المركز
            </span>
          </button>
        ) : (
          <button
            type="button"
            className="facet facet--idle"
            disabled={markazOptions.length === 0}
          >
            {markazOptions.length === 0
              ? "المركز — قائمةُ المراكز تأتي من catalog"
              : "اختر المركز"}
          </button>
        )}
      </div>
    </section>
  );
}
