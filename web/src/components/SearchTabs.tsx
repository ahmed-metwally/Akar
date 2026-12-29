/**
 * تبويبا البحث: وحداتٌ وكمبوندات.
 *
 * ═══ ولماذا تبويبان لا فهرسٌ واحدٌ بوسم ═══
 *
 * MELK-0012 يُلزم به نصّاً: «مشروعٌ واحدٌ بأربعين وحدة يغرق عشرين إعلان مالك
 * في أول شهر… **الوسمُ وحده لا يمنع الغرق؛ الفصلُ يمنعه**». فالفصلُ هنا ليس
 * شكلاً مستعاراً من منصةٍ أخرى — هو الضابطُ الثالث في القرار.
 *
 * **والوسيطُ `section` قائمٌ في العقد**، والخدمةُ تُرشِّح به على `seller_type`.
 * فالتبويبان واجهةٌ لما هو منفَّذٌ، لا وعدٌ بما سيُبنى.
 */
export const SECTIONS = [
  { key: "", label: "وحدات", note: "إعلاناتُ الملّاك" },
  { key: "developments", label: "كمبوندات", note: "وحداتُ المطوّرين" },
] as const;

export function SearchTabs({
  section,
  params,
}: {
  section: string;
  params?: Record<string, string>;
}) {
  return (
    <nav className="stabs" aria-label="قسمُ البحث">
      {SECTIONS.map((tab) => {
        // **ويُحمل ما اختاره الباحثُ معه بين التبويبين.** السعرُ والمساحةُ
        // والغرفُ تعني الشيءَ نفسَه في القسمين، وإسقاطُها عند التبديل يجعل
        // المقارنةَ بينهما مستحيلةً على من يقارن.
        const next = new URLSearchParams(params ?? {});
        next.delete("page");
        if (tab.key) next.set("section", tab.key);
        else next.delete("section");
        const query = next.toString();
        const on = section === tab.key;
        return (
          <a
            key={tab.key || "units"}
            className={`stabs__tab${on ? " is-on" : ""}`}
            href={`/listings${query ? `?${query}` : ""}`}
            aria-current={on ? "page" : undefined}
          >
            <span className="stabs__label">{tab.label}</span>
            <span className="stabs__note">{tab.note}</span>
          </a>
        );
      })}
    </nav>
  );
}

/** القسمُ المقروءُ من الرابط — وما ليس `developments` فهو الملّاك. */
export function readSection(raw: string | undefined): string {
  return raw === "developments" ? "developments" : "";
}
