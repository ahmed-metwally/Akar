import type { AreaCount, AreaShape } from "@/lib/api/areas";

/**
 * خريطةُ مصر على الرئيسية: أين الإعلاناتُ فعلاً.
 *
 * ═══ ولمَ مضلّعاتُنا لا خريطةٌ مُبلَّطة ═══
 *
 * المراجعُ تضع خريطةً مُبلَّطة (Google/OSM) بدبابيسَ عليها. وهي الصحيحةُ على
 * **صفحة النتائج**، حيث يُراد شارعٌ ومسافةٌ وتقريب. وعلى الرئيسية السؤالُ
 * آخر: «أين المعروضُ في مصر؟» — وجوابُه بلدٌ كاملٌ في لقطةٍ واحدة.
 *
 * ولهذا ثلاثةُ مكاسبَ لا تُشترى بالبلاط:
 *
 * - **تُصيَّر من الخادم**، فيقرؤها الزاحفُ ومن لا جافاسكربتَ عنده. وMELK-0029
 *   يبني حجّتَه كلَّها على الفهرسة.
 * - **بلا طلبِ بلاطاتٍ إلى طرفٍ ثالث**: لا انتظارَ على شبكةٍ مصرية، ولا عنوانَ
 *   زائرٍ يُسرَّب إلى خادمِ بلاطات، ولا حزمةَ خرائطَ في الحزمة.
 * - **والحدودُ رسميةٌ لا تقريبية**: هي حدودُ CAPMAS/OCHA نفسُها التي يُرشَّح
 *   عليها البحث. فما تراه العينُ على الخريطة هو ما يُرجعه الترشيح بالضبط.
 *
 * والخريطةُ المُبلَّطةُ تبقى مطلوبةً على `/listings`، وهي عملٌ مستقلّ.
 *
 * ═══ والإسقاطُ مستوٍ بتصحيحِ خطِّ العرض ═══
 *
 * مصرُ بين 22° و32° شمالاً، ودرجةُ الطول هناك أقصرُ من درجة العرض بنحو 11٪.
 * ورسمُها بلا تصحيحٍ يجعلها أعرضَ مما هي. فالطولُ يُضرب في جيبِ تمامِ متوسّطِ
 * العرض — وهو ما يكفي لبلدٍ بهذا الامتداد، بلا مكتبةِ إسقاط.
 */
const PAD = 8;
const W = 1000;

/** درجاتُ التلوين: من لا شيءَ إلى الكحليِّ الكامل.
 *
 *  **بحدودٍ مطلقةٍ لا بنسبةٍ إلى الأكبر.** كان السُّلَّمُ لوغاريتمياً منسوباً
 *  إلى أكبر محافظة، فحين كان الأكبرُ ستةَ إعلاناتٍ وقعت الواحدةُ والستُّ في
 *  درجتين متجاورتين — فظهرت الخريطةُ بلونٍ واحدٍ تقريباً ولم يُقرأ التدرُّج.
 *  ونسبةٌ إلى الأكبر تُغيّر معنى اللون كلَّما نُشر إعلان، فلا يُقارَن اليومُ
 *  بالأمس. والحدودُ المطلقةُ تثبت.
 */
const SHADES = [
  { min: 25, fill: "var(--color-navy)", label: "25+" },
  { min: 10, fill: "#2b4868", label: "10–24" },
  { min: 4, fill: "#5b7695", label: "4–9" },
  { min: 1, fill: "#9db0c5", label: "1–3" },
] as const;

function shadeOf(count: number) {
  if (count <= 0) return "var(--color-panel)";
  return (SHADES.find((s) => count >= s.min) ?? SHADES[SHADES.length - 1]!)
    .fill;
}

export function EgyptMap({
  shapes,
  counts,
  hrefFor,
  emptyLabel = "لا إعلانات بعد",
  listTitle,
}: {
  shapes: readonly AreaShape[];
  counts: readonly AreaCount[];
  /** **الرابطُ يُمرَّر ولا يُبنى هنا**: خريطةُ الرئيسية تنزل إلى صفحة المحافظة،
   *  وخريطةُ المحافظة إلى صفحة المركز. ومكوّنٌ يبني مسارَه بنفسه يُجبر كلَّ
   *  مستوىً جديدٍ على تعديله. */
  hrefFor: (shape: AreaShape) => string;
  emptyLabel?: string;
  listTitle?: string;
}) {
  if (!shapes.length) return null;

  const byId = new Map(counts.map((c) => [c.id, c.listing_count ?? 0]));

  // حدودُ البلد تُحسب من المضلّعات نفسِها، فلا رقمَ مكتوبٌ بيد يَبلى.
  let minLon = Infinity,
    maxLon = -Infinity,
    minLat = Infinity,
    maxLat = -Infinity;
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

  /** مسارُ محافظة. والتقريبُ إلى عُشر البكسل يحذف نقاطاً لا تُرى ويُصغّر الصفحة. */
  const pathOf = (s: AreaShape) => {
    const out: string[] = [];
    for (const ring of s.rings) {
      let last = "";
      const pts: string[] = [];
      for (const [lon, lat] of ring) {
        const p = `${px(lon).toFixed(1)} ${py(lat).toFixed(1)}`;
        if (p !== last) {
          pts.push(p);
          last = p;
        }
      }
      if (pts.length > 2) out.push(`M${pts.join("L")}Z`);
    }
    return out.join("");
  };

  const ranked = [...shapes].sort(
    (a, b) => (byId.get(b.id) ?? 0) - (byId.get(a.id) ?? 0),
  );

  return (
    <div className="grid gap-8 lg:grid-cols-[1.55fr_1fr] lg:items-start">
      <figure className="m-0 border border-hair bg-paper p-4">
        <svg
          viewBox={`0 0 ${W} ${H}`}
          className="block h-auto w-full"
          role="img"
          aria-label="خريطةُ مصر: المحافظاتُ التي فيها إعلاناتٌ منشورة"
        >
          {shapes.map((s) => {
            const n = byId.get(s.id) ?? 0;
            const shape = (
              <path
                d={pathOf(s)}
                fill={shadeOf(n)}
                stroke="var(--color-paper)"
                strokeWidth={1.2}
                className={
                  n > 0
                    ? "transition-[fill] hover:fill-[var(--color-gold)]"
                    : ""
                }
              >
                <title>
                  {s.name_ar} — {n > 0 ? `${n} إعلان` : emptyLabel}
                </title>
              </path>
            );
            // المحافظةُ الخاليةُ تُرسم ولا تُنقر: رابطٌ يفتح على فراغٍ وعدٌ كاذب.
            return n > 0 ? (
              <a key={s.id} href={hrefFor(s)}>
                {shape}
              </a>
            ) : (
              <g key={s.id}>{shape}</g>
            );
          })}
        </svg>

        <figcaption className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-micro text-faint">
          <span className="flex items-center gap-2">
            <span
              className="size-3"
              style={{ background: "var(--color-panel)" }}
            />
            لا إعلانات بعد
          </span>
          {[...SHADES].reverse().map((s) => (
            <span key={s.label} className="flex items-center gap-2">
              <span className="size-3" style={{ background: s.fill }} />
              {s.label}
            </span>
          ))}
          <span>الحدودُ رسمية — المصدر CAPMAS عبر OCHA COD-AB.</span>
        </figcaption>
      </figure>

      {/* القائمةُ بجانب الخريطة كما في المرجع: ما لا تقوله الألوانُ بدقّة. */}
      <div>
        {listTitle ? (
          <p className="mb-3 text-micro font-bold tracking-[0.18em] text-gold-deep">
            {listTitle}
          </p>
        ) : null}
        <ol className="divide-y divide-hair border border-hair bg-paper">
          {ranked.slice(0, 9).map((s) => {
            const n = byId.get(s.id) ?? 0;
            const body = (
              <>
                <span className="truncate">{s.name_ar}</span>
                <span className="shrink-0 tabular-nums text-faint">
                  {n > 0 ? `${n} إعلان` : "—"}
                </span>
              </>
            );
            return (
              <li key={s.id}>
                {n > 0 ? (
                  <a
                    className="flex items-center justify-between gap-3 px-4 py-3 text-small text-title hover:bg-mist hover:no-underline"
                    href={hrefFor(s)}
                  >
                    {body}
                  </a>
                ) : (
                  <span className="flex items-center justify-between gap-3 px-4 py-3 text-small text-faint">
                    {body}
                  </span>
                )}
              </li>
            );
          })}
        </ol>
      </div>
    </div>
  );
}
