import { formatPrice } from "@/lib/display";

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
  // **ونقطةٌ واحدةٌ ليست «لا تاريخ»**: كان القسمُ يختفي عن كل إعلانٍ أولِ نشر —
  // أي عن كلِّ إعلانٍ عند الإطلاق — فتغيب أظهرُ ما يميّز الصفحة في اليوم الذي
  // يراها فيه أولُ باحث. والمعروضُ حينها واقعةٌ واحدةٌ بتاريخها، لا تفسيرَ معها.
  if (points.length === 0) return null;

  const single = points.length === 1;

  const dates = new Intl.DateTimeFormat("ar-EG-u-nu-latn", {
    year: "numeric",
    month: "long",
    day: "numeric",
  });

  return (
    <section className="detail__block">
      <h2 className="detail__h2">
        {single ? "السعرُ على هذا العقار" : "تاريخُ السعر على هذا العقار"}
      </h2>
      <ol className="pricelog">
        {points.map((point) => (
          <li key={`${point.observed_at}-${point.price}`} className="pricelog__row">
            <span className="pricelog__when">
              {dates.format(new Date(point.observed_at))}
            </span>
            <span className="pricelog__what">
              {formatPrice(Number(point.price))} جنيه
            </span>
          </li>
        ))}
      </ol>
      <p className="section__hint">
        {single
          ? "واقعةٌ واحدة حتى الآن: أولُ سعرٍ مُلاحَظ على هذا العقار. وما يُنشر عليه لاحقاً يُضاف هنا بتاريخه."
          : "وقائعُ مُلاحَظة بتواريخها عبر إعلانات هذا العقار."}{" "}
        ولا تُجمع المنصةُ سعرَ البيع الفعلي ولا تسأل عنه.
      </p>
    </section>
  );
}
