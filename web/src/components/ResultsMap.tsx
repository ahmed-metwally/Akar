"use client";

import { useEffect, useRef } from "react";
import { formatView, type MapView } from "@/lib/map-view";

/**
 * خريطةُ النتائج — دبابيسُ على المواضع الدقيقة.
 *
 * ═══ وكانت دوائرَ، ولمَ تغيّرت ═══
 *
 * كان العقدُ لا يحمل إحداثيةَ المبنى أصلاً: يحمل `approx_center` مُزاحاً
 * عشوائياً عنها و`approx_radius_m` (تذكرة 01). والدبوسُ على مركزٍ مُزاحٍ يجمع
 * سوأتين — كشفاً موهوماً وثقةً كاذبة — فكانت الدائرةُ هي الصادقة.
 *
 * **ونقضَ ذلك قرارُ مالك المنتج (٢٤ ديسمبر ٢٠٢٦)**: العقدُ يحمل `location`
 * الدقيق، فالدبوسُ صار يقول حقاً «المبنى هنا». ولا دائرةَ تُرسم بعدها: دائرةٌ
 * حول موضعٍ معلومٍ تُخفي دقّةً عندنا ولا تحمي شيئاً.
 *
 * **وثمنُه**: الموضعُ علنيٌّ لكلِّ زائرٍ بلا تسجيل. وحَجْبُه يكون عند حدِّ
 * العرض في البوّابة لا هنا — وهذا الملفُّ يرسم ما يصله.
 *
 * ═══ والأيقونةُ مرسومةٌ لا مُحمَّلة ═══
 *
 * دبوسُ ليفليت الافتراضيُّ صورتان تُطلبان بمسارٍ نسبيّ، ويكسرهما أيُّ مُحزِّمٍ
 * يُعيد ترتيبَ الأصول — عطبٌ شهيرٌ يظهر دبابيسَ فارغة. فالأيقونةُ `divIcon`
 * بـSVG مكتوبٍ هنا: لا طلبَ شبكةٍ ولا أصلَ يُفقَد، وتتبع لونَ الهوية.
 *
 * ═══ ومصدرُ البلاطات يصل **خاصيةً من الخادم** ═══
 *
 * كان يُقرأ من `NEXT_PUBLIC_TILE_URL`. وتلك البادئةُ تعني أن القيمةَ تُحقَن في
 * الحزمة **وقتَ البناء لا وقتَ التشغيل** — فخادمٌ يضبط المتغيّرَ بعد البناء
 * يرى «الخريطةُ غيرُ مضبوطة» وكلُّ شيءٍ في محلّه، ولا شيءَ في السجلّ يدلّه.
 *
 * ولا عنوانَ مكتوبٌ في الكود: مصدرُ البلاطات قرارٌ تشغيليٌّ لا برمجيّ، وسياسةُ
 * بلاطات OpenStreetMap لا تسمح بحملٍ إنتاجيّ — فتثبيتُها افتراضاً يُخالفها
 * يومَ النشر بصمت. و`check-single-gateway.sh` يمنع العناوينَ المكتوبة أصلاً.
 *
 * وبغير ضبطٍ لا تُرسم الخريطةُ ويُقال لماذا — تعطُّلٌ ظاهرٌ لا صامت. والقائمةُ
 * تحتها تعمل في الحالين.
 *
 * ═══ وطبقةُ القمر الصناعي اختيارية ═══
 *
 * تُضبَط بمتغيّرَين مستقلَّين، فإن غابا ظهرت الخريطةُ بلا مُبدِّل. **ومزوِّدُها
 * غيرُ مزوِّد الشوارع غالباً**: لا توجد صورٌ فضائيةٌ مفتوحةُ المصدر بدقّةِ
 * مبنى، فهي منتَجٌ مرخَّصٌ يُشترى — والمتغيّرُ يجعل الاختيارَ تشغيلياً كأخيه.
 */

export type MapListing = {
  id: string;
  reference: string;
  title: string;
  markaz: string;
  priceLabel: string;
  /** السعرُ مختصراً لفقاعة الدبّوس («1.4 مليون»). وبغيره تُكتب `priceLabel`. */
  priceShort?: string;
  lat: number;
  lon: number;
  /** معرّفُ الغلاف، أو `null`. العنوانُ يُبنى منه كما في البطاقة. */
  coverPhoto?: string | null;
  rooms?: number | null;
  bathrooms?: number | null;
  areaLabel?: string | null;
};

/** دبوسٌ بلون الهوية. المرساةُ عند رأسه السفليِّ لا في وسطه.
 *
 *  **واللونُ من التوكن لا مكتوبٌ هنا**: كان ‎#714b67‎ صريحاً، فحين تغيّر
 *  بنفسجيُّ الهوية بقي هذا الدبّوس على لونه القديم وحدَه في الموقع كلِّه —
 *  وهو ما كشف التشتّت. و`var()` تعمل داخل الـ SVG المحقون لأنه في الوثيقة. */
const PIN_SVG =
  '<svg width="26" height="34" viewBox="0 0 26 34" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">' +
  '<path d="M13 33C13 33 25 20.2 25 12.7 25 6.2 19.6 1 13 1S1 6.2 1 12.7C1 20.2 13 33 13 33Z"' +
  ' fill="var(--color-brand)" stroke="var(--color-shell)" stroke-width="1.6"/>' +
  '<circle cx="13" cy="12.6" r="4.4" fill="#ffffff"/></svg>';

/** فقاعةُ سعرٍ محلَّ الدبّوس الأعمى (تذكرة 269).
 *
 *  **ولمَ السعرُ على الدبّوس لا في النافذة؟** الخريطةُ تُقرأ بالمسح لا
 *  بالنقر: من يوازن بين حيَّين يحتاج أن يرى الفرقَ دون أن يفتح عشرين
 *  نافذة. ودبوسٌ أعمى يجعل المقارنةَ عشرَ نقراتٍ بدل نظرةٍ واحدة — وهي
 *  المقارنةُ التي قام عليها المنتج (MELK-0017).
 *
 *  **والنصُّ يُهرَّب**: `priceLabel` مُصاغٌ عندنا، لكنّ بناءَ HTML بالوصل
 *  عادةٌ تُكتب مرةً وتُنسَخ إلى حقلٍ يكتبه مُعلِن. */
function priceBubble(label: string): string {
  const safe = label.replace(/[&<>"]/g, (c) =>
    ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c] ?? c,
  );
  return `<span class="melk-bubble__text">${safe}</span>`;
}

export function ResultsMap({
  listings,
  tileUrl,
  tileAttribution,
  satelliteUrl,
  satelliteAttribution,
  fill = false,
  view = null,
  inPlace = false,
}: {
  listings: readonly MapListing[];
  /** يُقرأ على الخادم من `TILE_URL`؛ الخاليةُ تعني «غير مضبوطة». */
  tileUrl?: string;
  tileAttribution?: string;
  /** طبقةُ القمر الصناعي — اختيارية. بلا الاثنين لا يظهر المُبدِّل. */
  satelliteUrl?: string;
  satelliteAttribution?: string;
  /** يملأ ما بقي من ارتفاع الشاشة — لصفحة الخريطة لا لعرضٍ داخل النتائج. */
  fill?: boolean;
  /** موضعٌ يُفتح عليه بدل الإحاطة بالدبابيس — من `?v=` في الرابط. */
  view?: MapView | null;
  /**
   * صفحةُ الخريطة (تذكرة 281): الموضعُ يُكتب في الرابط عند كلِّ تحريك، ونقرُ
   * البطاقة يفتح التفاصيلَ فوق الخريطة (`?listing=`) لا صفحةَ الإعلان.
   */
  inPlace?: boolean;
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
      // **العجلةُ تُكبّر على صفحة الخريطة وحدَها**: داخل صفحة نتائجٍ تُمرَّر، عجلةٌ
      // تُكبّر الخريطةَ تحبس التمريرَ فيها كلما مرّ المؤشّرُ فوقها.
      map = L.map(el, { scrollWheelZoom: inPlace, attributionControl: true })
        .setView(view ? [view.lat, view.lng] : [26.8, 30.8], view ? view.zoom : 6);
      const streets = L.tileLayer(tileUrl, {
        attribution: tileAttribution,
        maxZoom: 19,
        // **رماديةٌ على صفحة الخريطة**: ألوانُ البلاطات تنافس الدبابيسَ على العين،
        // والمسحُ يبحث عن الدبابيس. والقمرُ الصناعيُّ يبقى بألوانه — هو المقصود فيه.
        className: inPlace ? "melk-tiles--muted" : "",
      }).addTo(map);

      // **والمُبدِّلُ يظهر حين تُضبَط الطبقةُ الثانيةُ وحدَها.** مُبدِّلٌ بخيارٍ
      // واحدٍ عنصرُ واجهةٍ يَعِد بما لا يفعل.
      if (satelliteUrl && satelliteAttribution) {
        const satellite = L.tileLayer(satelliteUrl, {
          attribution: satelliteAttribution,
          maxZoom: 20,
        });
        L.control
          .layers(
            { "خريطة": streets, "قمر صناعي": satellite },
            {},
            { collapsed: false, position: "topleft" },
          )
          .addTo(map);
      }

      // **أيقونةٌ لكلِّ إعلانٍ لا واحدةٌ للجميع**: الفقاعةُ تحمل سعرَه.
      const iconOf = (item: MapListing) =>
        L.divIcon({
          html: `<span class="melk-bubble">${priceBubble(item.priceShort ?? item.priceLabel)}</span>` + PIN_SVG,
          className: "melk-pin melk-pin--priced",
          // العرضُ مرنٌ بحسب الرقم، فالمرساةُ على رأس الدبّوس السفليّ وحدَه.
          iconSize: [26, 34],
          iconAnchor: [13, 33],
          popupAnchor: [0, -44],
        });

      const pins = listings.map((item) =>
        L.marker([item.lat, item.lon], { icon: iconOf(item), title: item.title })
          .addTo(map!)
          // النصُّ يُبنى عقدةً لا سلسلةَ HTML: عنوانُ إعلانٍ فيه `<` يكسر
          // السلسلةَ ويفتح حقنَ وسمٍ من بياناتِ مستخدم.
          .bindPopup(popupOf(item, inPlace)),
      );

      // **إعلانٌ واحدٌ لا يُحتمل بـ`fitBounds`**: حدودُ نقطةٍ واحدةٍ صفرُ
      // المساحة، فيقفز التقريبُ إلى أقصاه وتظهر الصورةُ في بيتٍ واحد.
      // والموضعُ من الرابط يغلبهما: من عاد من التفاصيل أو من الدخول يعود إلى ما كان يراه.
      if (view) {
        // فُتحت عليه أعلاه.
      } else if (pins.length === 1) map.setView([listings[0]!.lat, listings[0]!.lon], 15);
      else map.fitBounds(L.featureGroup(pins).getBounds(), { padding: [34, 34] });

      if (inPlace) {
        const live = map;
        live.on("moveend", () => {
          const url = new URL(window.location.href);
          url.searchParams.set("v", formatView(live.getCenter(), live.getZoom()));
          window.history.replaceState(window.history.state, "", url);
        });
      }
    })();

    return () => {
      cancelled = true;
      map?.remove();
    };
    // `view` يُقرأ عند البناء وحدَه: الخريطةُ تكتبه في الرابط عند كلِّ تحريك، ولو
    // أعاد بناءها لقفزت إليه في كلِّ مرة.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [listings, tileUrl, tileAttribution, satelliteUrl, satelliteAttribution, inPlace]);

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
      className={fill ? "mappage__canvas w-full bg-panel" : "h-[520px] w-full border border-hair bg-panel"}
      role="application"
      aria-label="خريطةُ نتائج البحث — موضعُ كلِّ عقار"
    />
  );
}

/** محتوى النافذة المنبثقة، مبنيٌّ عقدةً لا سلسلة. */
/** البطاقةُ المختصرةُ التي تفتحها نقرةُ الدبّوس (تذكرة 269).
 *
 *  ═══ مستوَيان لا ثلاثة ولا واحد ═══
 *
 *  **واحدٌ لا يكفي**: دبوسٌ يقود مباشرةً إلى صفحة الإعلان يُخرج الباحثَ من
 *  الخريطة عند كلِّ فضول، فيفقد موضعَه ومقارنتَه ويعود بالرجوع.
 *
 *  **وثلاثةٌ زيادة**: نافذةٌ ثم لوحةٌ ثم صفحة. فهنا بطاقةٌ تُجيب «أيستحقّ
 *  الفتح؟» — صورةٌ وسعرٌ وغرفٌ ومساحة — ونقرةٌ واحدةٌ تفتح الصفحةَ الكاملة.
 *
 *  **وتُبنى بـ`createElement` لا بـ`innerHTML`**: محتواها من حمولةِ إعلانٍ
 *  يكتبه مُعلِن، ووصلُ HTML هنا بابُ حقنٍ في أصل الموقع.
 */
function popupOf(item: MapListing, inPlace: boolean) {
  const wrap = document.createElement("a");
  wrap.className = "melk-peek";
  // **الرابطُ صفحةُ الإعلان دائماً**: من يفتحه في لسانٍ جديدٍ يصل إلى شيءٍ كامل.
  // **والنقرةُ على صفحة الخريطة تفتح اللوحةَ فوقها** (MELK-0056 ⑤)، ومعها الموضعُ
  // الحاليُّ من الرابط — لا موضعُ ساعة البناء.
  wrap.href = `/listings/${item.id}`;
  if (inPlace) {
    wrap.addEventListener("click", (event) => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.button !== 0) return;
      event.preventDefault();
      const url = new URL(window.location.href);
      url.searchParams.set("listing", item.id);
      window.location.assign(url);
    });
  }

  if (item.coverPhoto) {
    const img = document.createElement("img");
    img.className = "melk-peek__photo";
    img.src = `/api/listings/${item.id}/photo/${item.coverPhoto}`;
    img.alt = "";
    img.loading = "lazy";
    wrap.append(img);
  } else {
    // **إطارٌ معلَنٌ لا صورةٌ مكسورة** — كما في بطاقة الفهرس.
    const blank = document.createElement("span");
    blank.className = "melk-peek__photo melk-peek__photo--none";
    blank.textContent = "بلا صورة";
    wrap.append(blank);
  }

  const body = document.createElement("div");
  body.className = "melk-peek__body";

  const title = document.createElement("strong");
  title.className = "melk-peek__title";
  title.textContent = item.title;

  const place = document.createElement("p");
  place.className = "melk-peek__place";
  place.textContent = item.markaz;

  const price = document.createElement("p");
  price.className = "melk-peek__price";
  price.textContent = item.priceLabel;

  body.append(title, place, price);

  // الشرائطُ تظهر بما وُجد: ما لا بيانَ له لا يُرسَم خانةً فارغة.
  const facts = [item.areaLabel, chip(item.rooms, "غرف"), chip(item.bathrooms, "حمام")]
    .filter((x): x is string => Boolean(x));
  if (facts.length) {
    const row = document.createElement("p");
    row.className = "melk-peek__facts";
    row.textContent = facts.join(" · ");
    body.append(row);
  }

  const more = document.createElement("span");
  more.className = "melk-peek__more";
  more.textContent = "التفاصيل الكاملة";
  body.append(more);

  wrap.append(body);
  return wrap;
}

function chip(value: number | null | undefined, unit: string) {
  return typeof value === "number" ? `${value} ${unit}` : null;
}
