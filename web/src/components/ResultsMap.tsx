"use client";

import { useEffect, useRef } from "react";

/**
 * خريطةُ النتائج — دوائرُ لا دبابيس.
 *
 * ═══ ولمَ دائرةٌ لا دبوس ═══
 *
 * العقدُ لا يحمل إحداثيةَ المبنى أصلاً: يحمل `approx_center` **مُزاحاً عشوائياً
 * عن المبنى** و`approx_radius_m`. والإزاحةُ تُحسب مرةً واحدةً في `catalog`
 * وتثبت، لأن مركزاً يُحسب عند كلِّ طلبٍ يُكشَف بمتوسّط طلباتٍ قليلة.
 *
 * **والدبوسُ يهدم ذلك كلَّه**: رأسُه نقطةٌ واحدةٌ يقرؤها الناظرُ «المبنى هنا»،
 * وهي ليست المبنى. والدائرةُ تقول ما هو صحيح: في هذا النطاق. فمن رسم دبوساً
 * على مركزٍ مُزاحٍ جمع بين سوأتين — كشفٍ موهومٍ وثقةٍ كاذبة.
 *
 * ولهذا لا `marker` في هذا الملف بحال.
 *
 * ═══ ومصدرُ البلاطات يصل **خاصيةً من الخادم** ═══
 *
 * كان يُقرأ هنا من `NEXT_PUBLIC_TILE_URL`. وتلك البادئةُ تعني أن القيمةَ
 * **تُحقَن في الحزمة وقتَ البناء لا وقتَ التشغيل** — فخادمٌ يضبط المتغيّرَ بعد
 * البناء يرى «الخريطةُ غيرُ مضبوطة» وكلُّ شيءٍ في محلّه، ولا شيءَ في السجلّ
 * يدلّه. وهو عطبٌ يظهر في النشر لا في التطوير، وأسوأُ أنواعه.
 *
 * فالقيمةُ تُقرأ على الخادم وتصل خاصيةً — تُضبَط وقتَ التشغيل، وتتبع العرفَ
 * القائمَ في هذا المستودع: `GATEWAY_BASE_URL` بلا بادئةٍ عمداً.
 *
 * ولا عنوانَ مكتوبٌ في الكود — لسببين:
 *
 * - **مصدرُ البلاطات قرارٌ تشغيليٌّ لا برمجيّ.** وسياسةُ استعمال بلاطات
 *   OpenStreetMap لا تسمح بحملٍ إنتاجيّ، فتثبيتُها افتراضاً في الكود يُخالفها
 *   يومَ النشر بصمت — ولا أحدَ ينتبه لأن الخريطةَ تعمل.
 * - و`check-single-gateway.sh` يمنع العناوينَ المكتوبة أصلاً.
 *
 * وبغير ضبطٍ لا تُرسم الخريطةُ ويُقال لماذا — تعطُّلٌ ظاهرٌ لا صامت. والقائمةُ
 * تحتها تعمل في الحالين.
 */


export type MapListing = {
  id: string;
  reference: string;
  title: string;
  markaz: string;
  priceLabel: string;
  lat: number;
  lon: number;
  radiusM: number;
};

export function ResultsMap({
  listings,
  tileUrl,
  tileAttribution,
}: {
  listings: readonly MapListing[];
  /** يُقرأ على الخادم من `TILE_URL`؛ الخاليةُ تعني «غير مضبوطة». */
  tileUrl?: string;
  tileAttribution?: string;
}) {
  const host = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const el = host.current;
    if (!el || !listings.length || !tileUrl || !tileAttribution) return;

    let cancelled = false;
    let map: import("leaflet").Map | null = null;

    // **تحميلٌ متأخّرٌ داخل التأثير**: ليفليت يلمس `window` وقتَ الاستيراد،
    // فاستيرادُه في الأعلى يُسقط التصييرَ الخادميَّ للصفحة كلِّها.
    void (async () => {
      const L = (await import("leaflet")).default;
      await import("leaflet/dist/leaflet.css");
      if (cancelled || !host.current) return;

      // **الموضعُ يُضبَط قبل أيِّ طبقة.** خريطةٌ بلا موضعٍ ليس لها إسقاطٌ بعد،
      // فأولُ `addTo` يسقط في `layerPointToLatLng` على `undefined`. ومصرُ
      // موضعٌ أوّليٌّ يُستبدَل فوراً بـ`fitBounds` على النتائج.
      map = L.map(el, { scrollWheelZoom: false, attributionControl: true })
        .setView([26.8, 30.8], 6);
      L.tileLayer(tileUrl, { attribution: tileAttribution, maxZoom: 18 }).addTo(map);

      const circles = listings.map((item) =>
        L.circle([item.lat, item.lon], {
          radius: item.radiusM,
          color: "#0f2a44",
          weight: 1.5,
          fillColor: "#b08d57",
          fillOpacity: 0.3,
        })
          .addTo(map!)
          .bindPopup(
            // النصُّ يُبنى عقدةً لا سلسلةَ HTML: عنوانُ إعلانٍ فيه `<` يكسر
            // السلسلةَ ويفتح حقنَ وسمٍ من بياناتِ مستخدم.
            popupOf(item),
          ),
      );

      // ═══ حدٌّ أدنى بالبكسل للدائرة ═══
      //
      // نصفُ القطر الحقيقيُّ 500 متر. وعلى تقريبٍ يرى مصرَ كلَّها يصير ذلك
      // بكسلين: دوائرُ لا تُرى ولا تُنقر، وخريطةٌ تبدو خاليةً وهي ممتلئة.
      //
      // **والتوسيعُ هو الاتّجاهُ الآمن**: الدائرةُ المرسومةُ أوسعُ من النطاق
      // الحقيقيِّ أبداً، لا أضيق. فهي تقول «في مكانٍ ما هنا» بقدرٍ أقلَّ من
      // المعرفة لا أكثر — ولو ضيّقناها لصارت تَعِد بدقّةٍ ليست عندنا.
      const MIN_PX = 9;
      const sizeToZoom = () => {
        if (!map) return;
        const c = map.getCenter();
        // كم متراً يساوي بكسلٌ واحدٌ عند هذا التقريب وخطِّ العرض هذا.
        const mPerPx =
          (40075016.686 * Math.cos((c.lat * Math.PI) / 180)) /
          (256 * Math.pow(2, map.getZoom()));
        for (const [i, circle] of circles.entries())
          circle.setRadius(Math.max(listings[i]!.radiusM, MIN_PX * mPerPx));
      };
      map.on("zoomend", sizeToZoom);

      map.fitBounds(L.featureGroup(circles).getBounds(), { padding: [28, 28] });
      sizeToZoom();
    })();

    return () => {
      cancelled = true;
      map?.remove();
    };
  }, [listings, tileUrl, tileAttribution]);

  if (!listings.length) return null;

  if (!tileUrl || !tileAttribution) {
    return (
      <p className="border border-hair bg-panel p-6 text-center text-small text-muted">
        الخريطةُ غيرُ مضبوطة: مصدرُ البلاطات يُقرأ من{" "}
        <code className="font-semibold">TILE_URL</code> و
        <code className="font-semibold">TILE_ATTRIBUTION</code> في بيئة الخادم.
        والنتائجُ معروضةٌ كاملةً تحتها.
      </p>
    );
  }

  return (
    <div
      ref={host}
      // الارتفاعُ مكتوبٌ لأن ليفليت يقيس حاويتَه عند الإنشاء، وحاويةٌ بارتفاع
      // صفرٍ تُنشئ خريطةً لا تُرسم ولا تُخطئ.
      className="h-[520px] w-full border border-hair bg-panel"
      role="application"
      aria-label="خريطةُ نتائج البحث — نطاقاتٌ تقريبيةٌ لا مواقعُ مبانٍ"
    />
  );
}

/** محتوى النافذة المنبثقة، مبنيٌّ عقدةً لا سلسلة. */
function popupOf(item: MapListing) {
  const wrap = document.createElement("div");
  wrap.className = "melk-popup";

  const place = document.createElement("p");
  place.textContent = item.markaz;

  const link = document.createElement("a");
  link.href = `/listings/${item.id}`;
  link.textContent = item.title;

  const price = document.createElement("p");
  price.textContent = item.priceLabel;

  const note = document.createElement("p");
  note.className = "melk-popup__note";
  note.textContent = "النطاقُ تقريبيّ — لا موقعُ المبنى.";

  wrap.append(place, link, price, note);
  return wrap;
}
