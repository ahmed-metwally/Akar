import { makeT } from "@/lib/i18n/translate";
import type { Locale } from "@/lib/i18n/locale";

/**
 * مُبدِّلُ «قائمة / خريطة».
 *
 * **روابطُ لا أزرار.** الحالةُ في العنوان (`?view=map`)، فالصفحةُ تُصيَّر على
 * الخادم في الوضعين: تُفهرَس، وتُشارَك برابطها، ويعمل زرُّ الرجوع، وتعمل بلا
 * جافاسكربت. ومُبدِّلٌ بحالةٍ في المتصفّح وحدَه يخسر الأربعةَ جميعاً.
 */
export function ViewSwitch({
  view,
  hrefFor,
  locale = "ar",
}: {
  view: "list" | "map";
  /** يبني العنوانَ نفسَه بوضعٍ آخر، فيحفظ كلَّ المرشِّحات. */
  hrefFor: (view: "list" | "map") => string;
  /** لغةُ الصفحة — والمكوّنُ خادميٌّ لأن `hrefFor` دالة. */
  locale?: Locale;
}) {
  const t = makeT(locale);
  const OPTIONS = [
    { key: "list" as const, label: "قائمة" },
    { key: "map" as const, label: "خريطة" },
  ];

  return (
    <div className="inline-flex border border-edge" role="group" aria-label={t("طريقة العرض")}>
      {OPTIONS.map((o) =>
        o.key === view ? (
          <span
            key={o.key}
            aria-current="true"
            className="bg-shell px-5 py-2 text-small font-semibold text-on-dark"
          >
            {t(o.label)}
          </span>
        ) : (
          <a
            key={o.key}
            href={hrefFor(o.key)}
            className="px-5 py-2 text-small text-muted hover:bg-mist hover:text-title hover:no-underline"
          >
            {t(o.label)}
          </a>
        ),
      )}
    </div>
  );
}
