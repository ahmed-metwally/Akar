import { localHref, type Locale } from "@/lib/i18n/locale";
import { makeT } from "@/lib/i18n/translate";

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
  { key: "", label: "وحدات", note: "إعلانات الملاك" },
  { key: "developments", label: "كمبوندات", note: "وحدات المطورين" },
] as const;

export function SearchTabs({
  section,
  params,
  locale = "ar",
}: {
  section: string;
  params?: Record<string, string>;
  /** لغةُ الصفحة — يمرّرها مكوّنُ الخادم؛ فالدالةُ `readSection` تبقى خادميةً معه. */
  locale?: Locale;
}) {
  const t = makeT(locale);
  const href = (path: string) => localHref(locale, path);
  return (
    <nav className="stabs" aria-label={t("قسم البحث")}>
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
            href={href(`/listings${query ? `?${query}` : ""}`)}
            aria-current={on ? "page" : undefined}
          >
            <span className="stabs__label">{t(tab.label)}</span>
            <span className="stabs__note">{t(tab.note)}</span>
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
