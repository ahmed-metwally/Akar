"use client";

import { useRef, useState } from "react";
import type { AreaCount, AreaShape } from "@/lib/api/areas";
import { ChevronIcon, GridIcon, HomeIcon, PinIcon } from "./icons";
import { useT } from "@/lib/i18n/client";

/**
 * خريطةُ مصر على الرئيسية: أين الإعلاناتُ فعلاً.
 *
 * ═══ ومضلّعاتُنا فوق صورةِ قمرٍ صناعي ═══
 *
 * الخلفيةُ صورةٌ واحدةٌ ساكنةٌ نستضيفها بأنفسنا (`/egypt-sat.jpg`)، لا بلاطاتٌ
 * تُطلب من طرفٍ ثالثٍ عند كلِّ زيارة. فلا انتظارَ على شبكةٍ مصرية، ولا عنوانَ
 * زائرٍ يُسرَّب إلى خادمِ بلاطات، ولا حزمةَ خرائطَ في الحزمة — وتبقى الصفحةُ
 * مُصيَّرةً من الخادم كما يقتضي MELK-0029.
 *
 * **والمصدرُ حرٌّ تجارياً**: Sentinel-2 cloudless نسخةُ 2016، تحت CC BY 4.0
 * صراحةً (ما بعدها غيرُ تجاري). والنسبةُ واجبةُ ترخيصٍ لا زينة، فهي مكتوبةٌ
 * تحت اللوحين.
 *
 * **وإسقاطُ الصورة هو إسقاطُنا بعينه**: طُلبت من WMS بـ EPSG:4326 (شبكةٌ خطيةٌ
 * في الطول والعرض مثلُنا)، وبعرضٍ إلى ارتفاعٍ يساوي نسبةَ الصندوق مضروبةً في
 * جيب تمام متوسّط العرض — فالخدمةُ تمطّها إلى تصحيحِ خطِّ العرض نفسِه الذي
 * نرسم به. فتنطبق الحدودُ على اليابسة بلا مكتبةِ إسقاط.
 *
 * **وإن غابت الصورة** — ولم تُجلب بعد — تظهر الخريطةُ كما كانت: أرضيةٌ كحليةٌ
 * ومحافظاتٌ رملية. الطبقتان تحتها لهذا الغرض، لا زينةً مكرّرة.
 *
 * ═══ والتكبيرُ حقيقيٌّ لا زرٌّ معروض ═══
 *
 * نموذجُ مالك المنتج يرسم أزرارَ تكبيرٍ وتصغير. وزرٌّ لا يفعل شيئاً أسوأُ من
 * زرٍّ غائب — فهي تحرّك `viewBox` فعلاً، والجرُّ يُحرّك المشهد. ولا حاجةَ إلى
 * بلاطاتٍ جديدة: الصورةُ والمضلّعاتُ تكبر معاً داخل الـ SVG.
 *
 * **ولا زرَّ «موقعي»**: على خريطةٍ بمقياس بلدٍ كاملٍ لا يعني شيئاً.
 *
 * ═══ والإسقاطُ مستوٍ بتصحيحِ خطِّ العرض ═══
 *
 * مصرُ بين 22° و32° شمالاً، ودرجةُ الطول هناك أقصرُ من درجة العرض بنحو 11٪.
 * ورسمُها بلا تصحيحٍ يجعلها أعرضَ مما هي. فالطولُ يُضرب في جيبِ تمامِ متوسّطِ
 * العرض — وهو ما يكفي لبلدٍ بهذا الامتداد.
 */
const PAD = 8;
const W = 1000;

/** أرضيةُ اللوح ولونُ المحافظة الخالية — تظهران إن لم تُحمّل الصورة. */
const SEA = "#0b2d50";
const SAND = "#d8b08c";

/** صندوقُ الصورة الساكنة: الطول ثم العرض، كما طُلبت من الخدمة. */
const SAT = { src: "/egypt-sat.jpg", w: 24.0, s: 21.3, e: 37.5, n: 32.2 };

/** درجاتُ التلوين: من لا شيءَ إلى البنفسجيِّ الكامل.
 *
 *  **بحدودٍ مطلقةٍ لا بنسبةٍ إلى الأكبر.** كان السُّلَّمُ لوغاريتمياً منسوباً
 *  إلى أكبر محافظة، فحين كان الأكبرُ ستةَ إعلاناتٍ وقعت الواحدةُ والستُّ في
 *  درجتين متجاورتين — فظهرت الخريطةُ بلونٍ واحدٍ تقريباً ولم يُقرأ التدرُّج.
 *  ونسبةٌ إلى الأكبر تُغيّر معنى اللون كلَّما نُشر إعلان، فلا يُقارَن اليومُ
 *  بالأمس. والحدودُ المطلقةُ تثبت.
 *
 *  **والدرجاتُ مشتقّةٌ من البنفسجيِّ الواحد لا مكتوبةٌ بيد**: `color-mix` تمزج
 *  التوكنَ بالأبيض بنِسَبٍ ثابتة، فتتبع الهويةَ بلا يدٍ تمسّها. والمزجُ في
 *  `oklab` لا `srgb`: الثاني يُنتج درجاتٍ وسطى طينيةً لأن الإضاءةَ فيه غيرُ
 *  موحّدة الإدراك.
 */
const MIX = (p: number) => `color-mix(in oklab, var(--color-brand) ${p}%, white)`;

const SHADES = [
  { min: 25, fill: "var(--color-brand)", label: "25+" },
  { min: 10, fill: MIX(74), label: "10–24" },
  { min: 4, fill: MIX(50), label: "4–9" },
  { min: 1, fill: MIX(28), label: "1–3" },
] as const;

function shadeOf(count: number) {
  if (count <= 0) return null;
  return (SHADES.find((s) => count >= s.min) ?? SHADES[SHADES.length - 1]!).fill;
}

export function EgyptMap({
  shapes,
  counts,
  hrefs,
  emptyLabel = "لا إعلانات بعد",
  listTitle,
  allHref = "/listings",
  names,
}: {
  shapes: readonly AreaShape[];
  counts: readonly AreaCount[];
  /** **الروابطُ تُمرَّر مبنيّةً ولا تُبنى هنا**: خريطةُ الرئيسية تنزل إلى صفحة
   *  المحافظة، وخريطةُ المحافظة إلى ترشيحٍ على المركز. ومكوّنٌ يبني مسارَه
   *  بنفسه يُجبر كلَّ مستوىً جديدٍ على تعديله.
   *
   *  **وجدولٌ لا دالّة**: هذا المكوّنُ صار مكوّنَ عميلٍ (التكبيرُ والجرُّ)،
   *  ولا تُمرَّر دالّةٌ من مكوّن خادمٍ إلى مكوّن عميل — تُسلسَل البياناتُ ولا
   *  تُسلسَل الدوالّ، فيسقط البناء. */
  hrefs: Readonly<Record<string, string>>;
  emptyLabel?: string;
  listTitle?: string;
  allHref?: string;
  /** أسماءُ العرض بالمعرّف — للإنجليزية حيث لا تحمل المضلّعاتُ `name_en`. */
  names?: Readonly<Record<string, string>>;
}) {
  const { t, locale, href } = useT();
  const [view, setView] = useState<"map" | "list">("map");
  const [box, setBox] = useState<null | { x: number; y: number; w: number; h: number }>(null);
  const drag = useRef<null | { px: number; py: number; x: number; y: number; k: number }>(null);

  if (!shapes.length) return null;

  const byId = new Map(counts.map((c) => [c.id, c.listing_count ?? 0]));
  // **الاسمُ في لغة الصفحة**: المُمرَّرُ أولاً، ثم `name_en` من العدّادات أو من
  // المضلّع نفسِه إن حمله، ثم العربيّ — فلا خانةَ فارغةٌ على الخريطة.
  const enById = new Map(counts.map((c) => [c.id, c.name_en]));
  const nameOf = (s: AreaShape): string =>
    locale === "en"
      ? names?.[s.id] || enById.get(s.id) || (s as { name_en?: string }).name_en || s.name_ar
      : s.name_ar;
  const empty = t(emptyLabel);

  // حدودُ البلد تُحسب من المضلّعات نفسِها، فلا رقمَ مكتوبٌ بيد يَبلى.
  let minLon = Infinity, maxLon = -Infinity, minLat = Infinity, maxLat = -Infinity;
  for (const s of shapes)
    for (const ring of s.rings)
      for (const [lon, lat] of ring) {
        if (lon < minLon) minLon = lon;
        if (lon > maxLon) maxLon = lon;
        if (lat < minLat) minLat = lat;
        if (lat > maxLat) maxLat = lat;
      }

  const k = Math.cos((((minLat + maxLat) / 2) * Math.PI) / 180);
  const scale = (W - PAD * 2) / ((maxLon - minLon) * k);
  const H = Math.round((maxLat - minLat) * scale + PAD * 2);
  const px = (lon: number) => PAD + (lon - minLon) * k * scale;
  const py = (lat: number) => PAD + (maxLat - lat) * scale;

  const full = { x: 0, y: 0, w: W, h: H };
  const vb = box ?? full;

  /** التكبيرُ حول مركز المشهد، مقيَّدٌ بحدود اللوح فلا يخرج إلى الفراغ. */
  const zoom = (factor: number) => {
    const cx = vb.x + vb.w / 2, cy = vb.y + vb.h / 2;
    const w = Math.min(W, Math.max(W * 0.22, vb.w * factor));
    const h = (w / W) * H;
    setBox(clamp({ x: cx - w / 2, y: cy - h / 2, w, h }));
  };
  const clamp = (b: { x: number; y: number; w: number; h: number }) => ({
    w: b.w, h: b.h,
    x: Math.min(Math.max(0, b.x), W - b.w),
    y: Math.min(Math.max(0, b.y), H - b.h),
  });

  const pathOf = (s: AreaShape) => {
    const out: string[] = [];
    for (const ring of s.rings) {
      let last = "";
      const pts: string[] = [];
      for (const [lon, lat] of ring) {
        const p = `${px(lon).toFixed(1)} ${py(lat).toFixed(1)}`;
        if (p !== last) { pts.push(p); last = p; }
      }
      if (pts.length > 2) out.push(`M${pts.join("L")}Z`);
    }
    return out.join("");
  };

  const bboxOf = (s: AreaShape) => {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const ring of s.rings)
      for (const [lon, lat] of ring) {
        const x = px(lon), y = py(lat);
        if (x < x0) x0 = x; if (x > x1) x1 = x;
        if (y < y0) y0 = y; if (y > y1) y1 = y;
      }
    return { x0, x1, y0, y1 };
  };

  /** ═══ أسماءُ المحافظات — كلُّها بلا استثناء ═══
   *
   *  الموضعُ من نقطة الوسم الرسمية لا من مركز ثقل المضلّع: مركزُ الثقل يقع
   *  **خارجَ** الشكل في كلِّ منطقةٍ مقعّرة أو مجزّأة — والبحرُ الأحمر والوادي
   *  الجديد كذلك — فيطير الاسمُ إلى جارته. والمصدرُ الرسميُّ يحمل نقطةً لكلِّ
   *  عقدة (MELK-0040)، وهي داخلَ الشكل بالتعريف.
   *
   *  **وكانت الأسماءُ تُسقَط حين لا يسعها شكلُها**، فتغيب محافظاتُ الدلتا
   *  العشرُ كلُّها — وهي أكثفُ ما في البلد سكّاناً. وقرّر مالكُ المنتج (٢٤
   *  ديسمبر ٢٠٢٦) إظهارَها جميعاً.
   *
   *  **فالحلُّ ما تفعله أطالسُ الورق**: حجمٌ واحدٌ للجميع، ومن لا يسعه موضعُه
   *  يُزاح إلى أقرب فراغٍ ويُوصَل بخيطٍ رفيع. والترتيبُ بالمساحة تنازلياً:
   *  الكبيرةُ تحتفظ بموضعها الصحيح، والصغيرةُ هي التي تُزاح — عكسُه يطرد
   *  الاسمَ من وسط شكله الواسع بلا داعٍ.
   *
   *  والمواضعُ تُحسب مرّةً على المقياس الكامل لا عند كلِّ تكبير: الحسابُ ثابتٌ
   *  فلا ترقص الأسماءُ أثناء الجرّ. **ويصغر الخطُّ مع التكبير عكسياً** فيبقى
   *  حجمُه على الشاشة ثابتاً.
   */
  const kz = vb.w / W;
  const PT = 13;
  const placed: { x0: number; x1: number; y0: number; y1: number }[] = [];
  const labels = [...shapes]
    .filter((s) => s.lat !== null && s.lon !== null)
    .map((s) => {
      const b = bboxOf(s);
      return { s, area: (b.x1 - b.x0) * (b.y1 - b.y0) };
    })
    .sort((a, b) => b.area - a.area)
    .map(({ s }) => {
      const ax = px(s.lon!), ay = py(s.lat!);
      const w = nameOf(s).length * PT * 0.5, h = PT * 1.15;
      const hit = (cx: number, cy: number) => {
        const box = { x0: cx - w / 2, x1: cx + w / 2, y0: cy - h / 2, y1: cy + h / 2 };
        if (box.x0 < 2 || box.x1 > W - 2 || box.y0 < 2 || box.y1 > H - 2) return null;
        for (const p of placed)
          if (box.x0 < p.x1 && box.x1 > p.x0 && box.y0 < p.y1 && box.y1 > p.y0) return null;
        return box;
      };
      let box = hit(ax, ay);
      let cx = ax, cy = ay;
      if (!box) {
        // **البحثُ يبدأ من جهة الخارج لا من زاويةٍ ثابتة**: الازدحامُ كلُّه في
        // الدلتا، والفراغُ حولها في البحر والصحراء. فالاتّجاهُ المبتعدُ عن قلب
        // البلد يُجرَّب أولاً، ثم ما يجاوره يميناً ويساراً — فتتفتّح الأسماءُ
        // مروحةً إلى الخارج كما في الأطالس، لا تتكوّم في أوّل فجوةٍ تُصادَف.
        const away = Math.atan2(ay - H / 2, ax - W / 2);
        outer: for (const r of [PT * 1.7, PT * 3, PT * 4.6, PT * 6.6, PT * 9]) {
          for (let i = 0; i < 12; i++) {
            const step = Math.ceil(i / 2) * (i % 2 ? 1 : -1);
            const t = away + (step / 12) * Math.PI * 2;
            const tx = ax + Math.cos(t) * r * 1.5, ty = ay + Math.sin(t) * r;
            const got = hit(tx, ty);
            if (got) { box = got; cx = tx; cy = ty; break outer; }
          }
        }
      }
      // ما لم يجد فراغاً يُكتب في موضعه: اسمٌ متراكبٌ خيرٌ من اسمٍ غائب.
      if (!box) box = { x0: ax - w / 2, x1: ax + w / 2, y0: ay - h / 2, y1: ay + h / 2 };
      placed.push(box);
      const moved = Math.hypot(cx - ax, cy - ay) > PT * 1.2;
      return { id: s.id, name: nameOf(s), x: cx, y: cy, ax, ay, moved };
    });

  const ranked = [...shapes].sort((a, b) => (byId.get(b.id) ?? 0) - (byId.get(a.id) ?? 0));
  const top = ranked[0];
  const topCount = top ? (byId.get(top.id) ?? 0) : 0;
  const topAt = top && top.lat !== null && top.lon !== null && topCount > 0
    ? { x: ((px(top.lon) - vb.x) / vb.w) * 100, y: ((py(top.lat) - vb.y) / vb.h) * 100 }
    : null;

  const ctrl =
    "grid size-9 place-items-center rounded-full bg-paper/95 text-brand-deep shadow-[0_6px_16px_-6px_rgb(11_45_80/0.8)] transition-colors hover:bg-paper disabled:opacity-40";

  return (
    <>
      {/* مفتاحُ العرض — **لا يظهر على الواسع**: هناك اللوحان معاً، فلا شيءَ
          يُبدَّل. وعلى الضيّق يتراكمان فيختار الزائر. */}
      <div className="mb-3 flex justify-end gap-1 rounded-full lg:hidden">
        {([["map", t("خريطة"), <PinIcon key="m" size={15} />], ["list", t("قائمة"), <GridIcon key="l" size={14} />]] as const).map(
          ([v, label, ic]) => (
            <button
              key={v}
              type="button"
              onClick={() => setView(v)}
              aria-pressed={view === v}
              className={`inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-small font-semibold transition-colors ${
                view === v ? "bg-brand-deep text-on-dark" : "bg-panel text-muted"
              }`}
            >
              {ic}
              {label}
            </button>
          ),
        )}
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr] lg:items-start">
        {/* ═══ لوحُ الخريطة ═══ */}
        <figure
          className={`relative m-0 overflow-hidden rounded-[22px] shadow-[0_26px_60px_-30px_rgb(11_45_80/0.65)] ${
            view === "map" ? "" : "hidden lg:block"
          }`}
          style={{ background: SEA }}
        >
          <svg
            viewBox={`${vb.x} ${vb.y} ${vb.w} ${vb.h}`}
            className="block h-auto w-full touch-none select-none"
            style={{ cursor: box ? "grab" : "default" }}
            role="img"
            aria-label={t("خريطة مصر: المحافظات التي فيها إعلانات منشورة")}
            onPointerDown={(e) => {
              if (!box) return;
              drag.current = { px: e.clientX, py: e.clientY, x: vb.x, y: vb.y, k: vb.w / e.currentTarget.clientWidth };
              e.currentTarget.setPointerCapture(e.pointerId);
            }}
            onPointerMove={(e) => {
              const d = drag.current;
              if (!d) return;
              setBox(clamp({ w: vb.w, h: vb.h, x: d.x - (e.clientX - d.px) * d.k, y: d.y - (e.clientY - d.py) * d.k }));
            }}
            onPointerUp={() => { drag.current = null; }}
          >
            {/* ١ · أرضيةٌ وطبقةٌ رمليةٌ: ما يُرى إن لم تُحمَّل الصورة. */}
            <rect x={0} y={0} width={W} height={H} fill={SEA} />
            <g fill={SAND}>
              {shapes.map((s) => <path key={`b-${s.id}`} d={pathOf(s)} />)}
            </g>

            {/* ٢ · صورةُ القمر الصناعي، بصندوقها الجغرافيِّ مسقَطاً بإسقاطنا. */}
            <image
              href={SAT.src}
              x={px(SAT.w)}
              y={py(SAT.n)}
              width={px(SAT.e) - px(SAT.w)}
              height={py(SAT.s) - py(SAT.n)}
              preserveAspectRatio="none"
            />

            {/* ٣ · **ظلُّ الحدّ**: خطٌّ داكنٌ عريضٌ تحت الأبيض الرفيع. الحدُّ
                   الأبيضُ وحدَه يذوب في رمال الصحراء الفاتحة ويُقرأ في البحر
                   وحدَه — والزوجُ يُقرأ على كلِّ خلفية. */}
            <g fill="none" stroke="var(--color-brand-deep)" strokeOpacity={0.45}>
              {shapes.map((s) => (
                <path key={`s-${s.id}`} d={pathOf(s)} strokeWidth={3 * kz} />
              ))}
            </g>

            {/* ٤ · المحافظات: الخاليةُ حدودٌ بلا حشو فتظهر الصورةُ تحتها. */}
            {shapes.map((s) => {
              const n = byId.get(s.id) ?? 0;
              const fill = shadeOf(n);
              const shape = (
                <path
                  d={pathOf(s)}
                  fill={fill ?? "transparent"}
                  fillOpacity={fill ? 0.78 : 0}
                  stroke="var(--color-paper)"
                  strokeWidth={1.3 * kz}
                  strokeOpacity={0.95}
                  className={n > 0 ? "gov" : ""}
                >
                  {/* **نصٌّ واحدٌ لا أجزاء**: `<title>` يقبل نصّاً واحداً، وأجزاءٌ
                      متجاورةٌ تُصيَّر على الخادم نصّاً ويتوقّعها العميلُ عُقَداً،
                      فيفشل الترطيبُ وتُعاد الصفحةُ كلُّها في المتصفح. */}
                  <title>{`${nameOf(s)} — ${n > 0 ? t("{n} إعلان", { n }) : empty}`}</title>
                </path>
              );
              // المحافظةُ الخاليةُ تُرسم ولا تُنقر: رابطٌ يفتح على فراغٍ وعدٌ كاذب.
              return n > 0 ? <a key={s.id} href={href(hrefs[s.id] ?? "#")}>{shape}</a> : <g key={s.id}>{shape}</g>;
            })}

            {/* ٥ · الأسماءُ فوق الجميع كي لا يحجبها جارٌ يُرسَم بعدها. */}
            <g className="pointer-events-none font-ui" aria-hidden="true">
              {/* خيطُ الإشارة لمن أُزيح — يُرسم أولاً فيمرّ تحت الحروف. */}
              {labels.map((l) =>
                l.moved ? (
                  <line
                    key={`l-${l.id}`}
                    x1={l.ax} y1={l.ay} x2={l.x} y2={l.y}
                    stroke="var(--color-paper)"
                    strokeWidth={0.9 * kz}
                    strokeOpacity={0.65}
                  />
                ) : null,
              )}
              {labels.map((l) => (
                <g key={`t-${l.id}`}>
                  {/* نقطةٌ عند الموضع الحقيقيِّ حتى لا يضيع المرجعُ بعد الإزاحة. */}
                  {l.moved ? (
                    <circle cx={l.ax} cy={l.ay} r={1.9 * kz} fill="var(--color-paper)" fillOpacity={0.9} />
                  ) : null}
                  <text
                    x={l.x}
                    y={l.y}
                    fontSize={PT * kz}
                    fontWeight={700}
                    textAnchor="middle"
                    dominantBaseline="middle"
                    paintOrder="stroke"
                    fill="var(--color-paper)"
                    stroke="var(--color-brand-deep)"
                    strokeWidth={2.6 * kz}
                    strokeOpacity={0.7}
                  >
                    {l.name}
                  </text>
                </g>
              ))}
            </g>
          </svg>

          {/* ═══ أدواتُ التكبير — تعمل فعلاً ═══ */}
          <div className="absolute top-4 start-4 z-10 grid gap-2">
            <button type="button" className={ctrl} onClick={() => zoom(1 / 1.6)} aria-label={t("تكبير")}>+</button>
            <button type="button" className={ctrl} onClick={() => zoom(1.6)} aria-label={t("تصغير")} disabled={!box}>−</button>
            <button type="button" className={ctrl} onClick={() => setBox(null)} aria-label={t("إعادة الضبط")} disabled={!box}>
              <PinIcon size={15} />
            </button>
          </div>

          {/* ═══ شارةُ الأعلى ═══
              ثابتةٌ على صاحبة أكبر معروضٍ لا على محافظةٍ مكتوبةٍ بيد، وموضعُها
              من نقطة الوسم الرسمية نسبةً إلى المشهد — فتتبعه عند التكبير. */}
          {top && topAt && topAt.x > 2 && topAt.x < 98 && topAt.y > 6 && topAt.y < 98 ? (
            <>
              <span
                className="pointer-events-none absolute z-10 hidden -translate-x-1/2 -translate-y-[132%] rounded-[12px] border border-hair/60 bg-paper/95 px-3 py-2 text-center shadow-[0_10px_26px_-12px_rgb(11_45_80/0.8)] backdrop-blur-sm md:block"
                style={{ left: `${topAt.x}%`, top: `${topAt.y}%` }}
              >
                <span className="flex items-center justify-center gap-1.5 text-small font-bold text-brand-deep">
                  <HomeIcon size={15} />
                  {nameOf(top)}
                </span>
                <span className="mt-0.5 flex items-center justify-center gap-1.5 text-micro font-semibold text-muted tabular-nums">
                  <HomeIcon size={13} />
                  {topCount.toLocaleString("en-US")}
                </span>
              </span>
              <span
                className="pointer-events-none absolute z-10 hidden -translate-x-1/2 -translate-y-1/2 text-paper drop-shadow-[0_2px_4px_rgb(11_45_80/0.9)] md:block"
                style={{ left: `${topAt.x}%`, top: `${topAt.y}%` }}
                aria-hidden="true"
              >
                <PinIcon size={22} />
              </span>
            </>
          ) : null}

          <span className="absolute bottom-4 end-4 hidden items-center gap-2.5 rounded-full bg-paper/95 px-4 py-2 shadow-[0_8px_22px_-10px_rgb(11_45_80/0.8)] sm:flex">
            <span className="grid size-7 place-items-center rounded-full bg-brand-wash text-brand-deep" aria-hidden="true">
              <PinIcon size={15} />
            </span>
            <span className="leading-tight">
              <span className="block text-small font-bold text-brand-deep">{t("مصر")}</span>
              <span className="block text-micro text-muted">{t("جميع المحافظات")}</span>
            </span>
          </span>

          <figcaption className="absolute bottom-4 start-4 hidden flex-wrap items-center gap-x-3 gap-y-1 rounded-full bg-shell/70 px-3.5 py-2 text-[11px] text-on-dark/90 backdrop-blur-sm md:flex">
            <span className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full border border-on-dark/40" />
              {empty}
            </span>
            {[...SHADES].reverse().map((s) => (
              <span key={s.label} className="flex items-center gap-1.5">
                <span className="size-2.5 rounded-full" style={{ background: s.fill }} />
                {s.label}
              </span>
            ))}
          </figcaption>
        </figure>

        {/* ═══ لوحُ القائمة ═══ */}
        <div
          className={`relative rounded-[22px] bg-paper shadow-[0_22px_52px_-32px_rgb(17_24_39/0.45)] ${
            view === "list" ? "" : "hidden lg:block"
          }`}
        >
          {listTitle ? (
            <p className="flex items-center gap-2.5 rounded-t-[22px] bg-brand-deep px-5 py-3.5 font-display text-body font-bold text-on-dark">
              <ChartIcon />
              {t(listTitle)}
            </p>
          ) : null}

          <ol className="divide-y divide-hair/70 px-2">
            {ranked.slice(0, 9).map((s, i) => {
              const n = byId.get(s.id) ?? 0;
              const body = (
                <>
                  <span className="shrink-0 text-faint" aria-hidden="true">
                    <ChevronIcon size={15} flipped />
                  </span>
                  {/* **الرتبةُ لا صورةُ معلمٍ ولا شكلُ المحافظة.** لا مجموعةَ صورٍ
                      عندنا، والقائمةُ تُرتَّب بالبيانات فتتغيّر محافظاتُها. وشكلُ
                      المحافظة جرّبتُه فرأيتُه في 40×28 بكسلاً لطخةً لا تُعرَّف. */}
                  <span className="grid size-9 shrink-0 place-items-center rounded-[10px] bg-brand-wash text-small font-bold text-brand-deep tabular-nums" aria-hidden="true">
                    {(i + 1).toLocaleString("en-US")}
                  </span>
                  <span className="min-w-0 flex-1 truncate text-start font-semibold">{nameOf(s)}</span>
                  <span
                    className={[
                      "flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 tabular-nums",
                      n > 0 ? "bg-brand-wash text-brand-deep" : "bg-panel text-faint",
                    ].join(" ")}
                  >
                    <span className="text-small font-bold">{n > 0 ? n.toLocaleString("en-US") : "—"}</span>
                    <HomeIcon size={14} />
                  </span>
                </>
              );
              return (
                <li key={s.id}>
                  {n > 0 ? (
                    <a
                      className="flex items-center gap-3 rounded-[12px] px-3 py-2.5 text-small text-title transition-colors duration-150 hover:bg-brand-wash/60 hover:no-underline"
                      href={href(hrefs[s.id] ?? "#")}
                    >
                      {body}
                    </a>
                  ) : (
                    <span className="flex items-center gap-3 px-3 py-2.5 text-small text-faint">{body}</span>
                  )}
                </li>
              );
            })}
          </ol>

          <div className="px-5 pt-3 pb-5 text-center">
            <a
              href={href(allHref)}
              className="inline-flex items-center gap-2 rounded-full border border-brand/40 px-5 py-2 text-small font-semibold text-brand-deep no-underline transition-colors duration-150 hover:border-brand-deep hover:bg-brand-wash hover:no-underline"
            >
              {t("عرض كل المحافظات")}
              <ChevronIcon size={14} flipped />
            </a>
          </div>
        </div>
      </div>

      {/* نسبةُ المصدر واجبةُ ترخيصٍ لا زينة. */}
      <p className="mt-3 text-micro text-faint">
        {t("الحدود رسمية — المصدر CAPMAS عبر OCHA COD-AB. وصورة القمر الصناعي:")}{" "}
        <a className="text-faint underline" href="https://s2maps.eu">Sentinel-2 cloudless</a>{" "}
        by EOX IT Services GmbH (Contains modified Copernicus Sentinel data 2016 &amp; 2017).
      </p>
    </>
  );
}

/** أيقونةُ الترويسة في النموذج: أعمدةٌ بيانية. محليةٌ هنا لأنها لا تُستعمل غيرَه. */
function ChartIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <rect x="3" y="12" width="4.4" height="9" rx="1.2" />
      <rect x="9.8" y="6" width="4.4" height="15" rx="1.2" />
      <rect x="16.6" y="9" width="4.4" height="12" rx="1.2" />
    </svg>
  );
}
