"use client";

import { formatPrice } from "@/lib/display";
import { useT } from "@/lib/i18n/client";

/**
 * تاريخُ سعر **العقار** — وقائعُ مُلاحَظة بتواريخها (MELK-0007).
 *
 * **بلا تفسيرٍ ولا مؤشر**: لا «أقلّ من وسيط المنطقة»، ولا سهمٌ أخضر، ولا كلمةُ
 * «فرصة». الوسيطُ والمؤشرُ يأتيان من `analytics` وهو حدٌّ لم يُعبر بعد، وتفسيرٌ
 * يُكتب اليوم بغير بياناته دعوى لا معلومة.
 *
 * وهو أظهرُ ما يميّز هذه الصفحة: منصةٌ تبني على الإعلان تفقد التاريخَ مع كل
 * إعادةِ نشر، ومِلْك تقرؤه على العقار عبر إعلاناته المتعاقبة (MELK-0001).
 */
export function PriceHistory({
  points,
}: {
  points: readonly { price: string; observed_at: string }[];
}) {
  const { t, locale } = useT();
  if (points.length <= 1) return null;

  const dates = new Intl.DateTimeFormat(locale === "en" ? "en-GB" : "ar-EG-u-nu-latn", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return (
    <section className="detail__block">
      <h2 className="detail__h2">{t("تاريخ السعر على هذا العقار")}</h2>
      <ol className="pricelog">
        {points.map((point) => (
          <li key={`${point.observed_at}-${point.price}`} className="pricelog__row">
            <span className="pricelog__when">
              {dates.format(new Date(point.observed_at))}
            </span>
            <span className="pricelog__what">
              {formatPrice(Number(point.price))} {t("جنيه")}
            </span>
          </li>
        ))}
      </ol>
      <p className="section__hint">
        {t("وقائع ملاحظة بتواريخها عبر إعلانات هذا العقار. ولا تجمع المنصة سعر البيع الفعلي ولا تسأل عنه.")}
      </p>
    </section>
  );
}
