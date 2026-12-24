import type { AreaCount, AreaShape } from "@/lib/api/areas";
import { ChevronIcon, HomeIcon, PinIcon } from "./icons";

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
 *
 * ═══ والكسوةُ من نموذج مالك المنتج (٢٤ ديسمبر ٢٠٢٦) ═══
 *
 * أرضيةٌ كحليةٌ داكنة، ومحافظاتٌ رمليةٌ ما لم يكن فيها معروض، وحدودٌ بيضاء.
 * **ولا صورةَ قمرٍ صناعيٍّ تحتها**: النموذجُ يُظهر تصويراً فضائياً، ولا مزوّدَ
 * مفتوحَ المصدر يعطي هذه الدقّةَ بترخيصٍ يسمح بالإنتاج (سنتينل-2 عشرةُ أمتارٍ
 * للبكسل، وEsri وMapbox وBing مرخَّصة). ورسمُ صحراءَ وبحرٍ من عندنا تحت
 * الحدود الرسمية **تزويرُ جغرافيا** لا كسوة. فالأرضيةُ لونٌ صريحٌ يقول إنه لون.
 */
const PAD = 8;
const W = 1000;

/** أرضيةُ اللوح ولونُ المحافظة الخالية — من بكسلات النموذج لا من التخمين. */
const SEA = "#0b2d50";
const SAND = "#d8b08c";

/** درجاتُ التلوين: من لا شيءَ إلى البنفسجيِّ الكامل.
 *
 *  **بحدودٍ مطلقةٍ لا بنسبةٍ إلى الأكبر.** كان السُّلَّمُ لوغاريتمياً منسوباً
 *  إلى أكبر محافظة، فحين كان الأكبرُ ستةَ إعلاناتٍ وقعت الواحدةُ والستُّ في
 *  درجتين متجاورتين — فظهرت الخريطةُ بلونٍ واحدٍ تقريباً ولم يُقرأ التدرُّج.
 *  ونسبةٌ إلى الأكبر تُغيّر معنى اللون كلَّما نُشر إعلان، فلا يُقارَن اليومُ
 *  بالأمس. والحدودُ المطلقةُ تثبت.
 *
 *  **والدرجاتُ مشتقّةٌ من البنفسجيِّ الواحد لا مكتوبةٌ بيد** (قرارُ مالك
 *  المنتج، ٢٤ ديسمبر ٢٠٢٦: بنفسجيٌّ واحدٌ في كلِّ ما ظهر بنفسجياً). كانت أربعَ
 *  قيمٍ سداسيةٍ تعيش هنا وحدَها، فلم تتبع الهويةَ حين تغيّرت. و`color-mix`
 *  تمزج التوكنَ بالأبيض بنِسَبٍ ثابتة — فلو تغيّر الأساسُ تبعته الخريطةُ بلا
 *  يدٍ تمسّها. والمزجُ في `oklab` لا `srgb`: الثاني يُنتج درجاتٍ وسطى طينيةً
 *  لأن الإضاءةَ فيه غيرُ موحّدة الإدراك.
 */
const MIX = (p: number) => `color-mix(in oklab, var(--color-brand) ${p}%, white)`;
const SHADES = [
  { min: 25, fill: "var(--color-brand)", label: "25+" },
  { min: 10, fill: MIX(74), label: "10–24" },
  { min: 4, fill: MIX(50), label: "4–9" },
  { min: 1, fill: MIX(28), label: "1–3" },
] as const;

function shadeOf(count: number) {
  if (count <= 0) return SAND;
  return (SHADES.find((s) => count >= s.min) ?? SHADES[SHADES.length - 1]!).fill;
}

export function EgyptMap({
  shapes,
  counts,
  hrefFor,
  emptyLabel = "لا إعلانات بعد",
  listTitle,
  allHref = "/listings",
}: {
  shapes: readonly AreaShape[];
  counts: readonly AreaCount[];
  /** **الرابطُ يُمرَّر ولا يُبنى هنا**: خريطةُ الرئيسية تنزل إلى صفحة المحافظة،
   *  وخريطةُ المحافظة إلى صفحة المركز. ومكوّنٌ يبني مسارَه بنفسه يُجبر كلَّ
   *  مستوىً جديدٍ على تعديله. */
  hrefFor: (shape: AreaShape) => string;
  emptyLabel?: string;
  listTitle?: string;
  allHref?: string;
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

  const bboxOf = (s: AreaShape) => {
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const ring of s.rings)
      for (const [lon, lat] of ring) {
        const x = px(lon), y = py(lat);
        if (x < x0) x0 = x;
        if (x > x1) x1 = x;
        if (y < y0) y0 = y;
        if (y > y1) y1 = y;
      }
    return { x0, x1, y0, y1 };
  };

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

  /** ═══ أسماءُ المناطق على الخريطة ═══
   *
   *  **والموضعُ من نقطة الوسم الرسمية لا من مركز ثقل المضلّع.** مركزُ الثقل
   *  يقع **خارجَ** الشكل في كلِّ منطقةٍ مقعّرة أو مجزّأة — والبحرُ الأحمر
   *  والوادي الجديد كذلك — فيطير الاسمُ إلى جارته. والمصدرُ الرسميُّ يحمل
   *  نقطةً لكلِّ عقدة (MELK-0040)، وهي داخلَ الشكل بالتعريف.
   *
   *  **والحجمُ يتبع المساحةَ المتاحة، وما لا يسعه الشكلُ لا يُكتب.** محافظاتُ
   *  الدلتا متلاصقةٌ وصغيرة، وكتابةُ أسمائها كلِّها عند هذا المقياس تُنتج
   *  كومةً لا تُقرأ — وخريطةٌ مزدحمةٌ أسوأُ من خريطةٍ صامتة. والاسمُ الساقطُ
   *  موجودٌ في القائمة بجانبها وفي تلميح المرور، فلا يضيع.
   */
  const MIN_PT = 8.5;
  const labelOf = (s: AreaShape) => {
    if (s.lat === null || s.lon === null) return null;
    const { x0, x1, y0, y1 } = bboxOf(s);
    // عرضُ الحرف العربيِّ نحو 0.52 من حجم الخط في المتوسط.
    const fit = (x1 - x0) / (s.name_ar.length * 0.52);
    const size = Math.min(17, Math.max(MIN_PT, fit));
    if (size < MIN_PT || y1 - y0 < size * 1.3) return null;
    return { x: px(s.lon), y: py(s.lat), size };
  };

  /** صورةُ الصفِّ في القائمة: **شكلُ المحافظة نفسِها** مرسوماً في إطارٍ صغير.
   *
   *  النموذجُ يضع صورةَ معلمٍ سياحيٍّ لكلِّ محافظة. ولا مجموعةَ صورٍ عندنا، وأيُّ
   *  صورةٍ أضعها من عندي قد تقع على المحافظة الخطأ — والقائمةُ تُرتَّب بالبيانات
   *  فتتغيّر محافظاتُها. وشكلُ المحافظة مشتقٌّ من البيانات نفسِها، فلا يُخطئ
   *  أبداً، ويُعرّف المكان لمن يعرف خريطةَ بلده. ولو وصلت الصورُ لاحقاً حلّت
   *  محلَّه في هذا الموضع وحدَه.
   */
  const miniOf = (s: AreaShape) => {
    const { x0, x1, y0, y1 } = bboxOf(s);
    const w = Math.max(x1 - x0, 0.001), h = Math.max(y1 - y0, 0.001);
    const m = Math.max(w, h) * 0.12;
    return {
      viewBox: `${x0 - m} ${y0 - m} ${w + m * 2} ${h + m * 2}`,
      d: pathOf(s),
    };
  };

  const ranked = [...shapes].sort(
    (a, b) => (byId.get(b.id) ?? 0) - (byId.get(a.id) ?? 0),
  );
  const top = ranked[0];
  const topCount = top ? (byId.get(top.id) ?? 0) : 0;
  const topAt =
    top && top.lat !== null && top.lon !== null && topCount > 0
      ? { x: (px(top.lon) / W) * 100, y: (py(top.lat) / H) * 100 }
      : null;

  return (
    <>
    <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr] lg:items-start">
      {/* ═══ لوحُ الخريطة ═══ */}
      <figure className="relative m-0 overflow-hidden rounded-[22px] shadow-[0_26px_60px_-30px_rgb(11_45_80/0.65)]" style={{ background: SEA }}>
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
                strokeOpacity={0.9}
                className={
                  n > 0 ? "transition-[fill] hover:fill-[var(--color-brand-deep)]" : ""
                }
              >
                {/* **نصٌّ واحدٌ لا أجزاء**: `<title>` يقبل نصّاً واحداً، وأجزاءٌ
                    متجاورةٌ تُصيَّر على الخادم نصّاً ويتوقّعها العميلُ عُقَداً،
                    فيفشل الترطيبُ وتُعاد الصفحةُ كلُّها في المتصفح. */}
                <title>{`${s.name_ar} — ${n > 0 ? `${n} إعلان` : emptyLabel}`}</title>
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

          {/* الأسماءُ بعد المضلّعات كلِّها كي لا يحجبها جارٌ يُرسَم بعدها.
              و`paint-order` يضع الحدَّ تحت الحرف فيُقرأ على أيِّ لون،
              و`pointer-events` مُعطّلةٌ كي يبقى النقرُ على المنطقة لا على النصّ. */}
          <g
            className="pointer-events-none font-ui"
            paintOrder="stroke"
            textAnchor="middle"
            aria-hidden="true"
          >
            {shapes.map((s) => {
              const label = labelOf(s);
              if (!label) return null;
              const n = byId.get(s.id) ?? 0;
              // **الحبرُ يتبع درجةَ ما تحته لا حالةَ «فيه إعلانٌ أم لا»**:
              // الدرجتان الفاتحتان (أقلُّ من عشرة) تباينُ الأبيضِ عليهما 2.3
              // و1.6 — ولا يُنقذه حدٌّ داكنٌ تحت الحرف.
              const onLight = n < 10;
              return (
                <text
                  key={`t-${s.id}`}
                  x={label.x}
                  y={label.y}
                  fontSize={label.size}
                  fontWeight={700}
                  fill={onLight ? "var(--color-brand-deep)" : "var(--color-paper)"}
                  stroke={onLight ? "var(--color-paper)" : "var(--color-brand-deep)"}
                  strokeWidth={2.4}
                  strokeOpacity={onLight ? 0.75 : 0.6}
                >
                  {s.name_ar}
                </text>
              );
            })}
          </g>
        </svg>

        {/* ═══ شارةُ الأعلى ═══
            النموذجُ يضع فقاعةَ تلميحٍ على محافظةٍ بعينها. وهي هنا **ثابتةٌ على
            صاحبة أكبر معروض** لا على محافظةٍ مكتوبةٍ بيد: الفقاعةُ تتبع البيانات،
            وموضعُها من نقطة الوسم الرسمية نسبةً إلى الإطار — فتبقى فوقها مهما
            تغيّر حجمُ الشاشة. وتسقط كلَّها إن لم يكن في البلد معروضٌ بعد. */}
        {top && topAt ? (
          <span
            className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-[132%] rounded-[12px] border border-hair/60 bg-paper/95 px-3 py-2 text-center shadow-[0_10px_26px_-12px_rgb(11_45_80/0.8)] backdrop-blur-sm"
            style={{ left: `${topAt.x}%`, top: `${topAt.y}%` }}
          >
            <span className="flex items-center justify-center gap-1.5 text-small font-bold text-brand-deep">
              <HomeIcon size={15} />
              {top.name_ar}
            </span>
            <span className="mt-0.5 flex items-center justify-center gap-1.5 text-micro font-semibold text-muted tabular-nums">
              <HomeIcon size={13} />
              {topCount.toLocaleString("ar-EG")}
            </span>
          </span>
        ) : null}

        {/* دبّوسُ الموضع نفسُه — يُعلّم المحافظةَ تحت الفقاعة. */}
        {topAt ? (
          <span
            className="pointer-events-none absolute z-10 -translate-x-1/2 -translate-y-1/2 text-paper drop-shadow-[0_2px_4px_rgb(11_45_80/0.9)]"
            style={{ left: `${topAt.x}%`, top: `${topAt.y}%` }}
            aria-hidden="true"
          >
            <PinIcon size={22} />
          </span>
        ) : null}

        {/* شريحةُ البلد — حالةُ العرض الحالية، لا زرٌّ يَعِد بما لا يفعل. */}
        <span className="absolute bottom-4 start-4 hidden items-center gap-2.5 rounded-full bg-paper/95 px-4 py-2 shadow-[0_8px_22px_-10px_rgb(11_45_80/0.8)] sm:flex">
          <span className="grid size-7 place-items-center rounded-full bg-brand-wash text-brand-deep" aria-hidden="true">
            <PinIcon size={15} />
          </span>
          <span className="leading-tight">
            <span className="block text-small font-bold text-brand-deep">مصر</span>
            <span className="block text-micro text-muted">جميعُ المحافظات</span>
          </span>
        </span>

        {/* مفتاحُ الألوان داخل اللوح كما في النموذج — لا تحته. */}
        <figcaption className="absolute bottom-4 end-4 hidden flex-wrap items-center gap-x-3 gap-y-1 rounded-full bg-shell/70 px-3.5 py-2 text-[11px] text-on-dark/90 backdrop-blur-sm md:flex">
          <span className="flex items-center gap-1.5">
            <span className="size-2.5 rounded-full" style={{ background: SAND }} />
            {emptyLabel}
          </span>
          {[...SHADES].reverse().map((s) => (
            <span key={s.label} className="flex items-center gap-1.5">
              <span className="size-2.5 rounded-full" style={{ background: s.fill }} />
              {s.label}
            </span>
          ))}
        </figcaption>
      </figure>

      {/* ═══ لوحُ القائمة ═══
          ما لا تقوله الألوانُ بدقّة: الترتيبُ والعدد. */}
      <div className="relative rounded-[22px] bg-paper shadow-[0_22px_52px_-32px_rgb(17_24_39/0.45)]">
        {listTitle ? (
          <p className="flex items-center gap-2.5 rounded-t-[22px] bg-brand-deep px-5 py-3.5 font-display text-body font-bold text-on-dark">
            <ChartIcon />
            {listTitle}
          </p>
        ) : null}

        <ol className="divide-y divide-hair/70 px-2">
          {ranked.slice(0, 9).map((s) => {
            const n = byId.get(s.id) ?? 0;
            const mini = miniOf(s);
            const body = (
              <>
                <span className="shrink-0 text-faint" aria-hidden="true">
                  <ChevronIcon size={15} flipped />
                </span>
                {/* شكلُ المحافظة بدل صورةِ المعلم — انظر `miniOf`. */}
                <span className="grid h-10 w-14 shrink-0 place-items-center overflow-hidden rounded-[8px] bg-brand-wash" aria-hidden="true">
                  <svg viewBox={mini.viewBox} className="h-7 w-10">
                    <path d={mini.d} fill={n > 0 ? "var(--color-brand)" : "var(--color-edge)"} />
                  </svg>
                </span>
                <span className="min-w-0 flex-1 truncate text-start font-semibold">{s.name_ar}</span>
                <span
                  className={[
                    "flex shrink-0 items-center gap-1.5 rounded-full px-3 py-1.5 tabular-nums",
                    n > 0 ? "bg-brand-wash text-brand-deep" : "bg-panel text-faint",
                  ].join(" ")}
                >
                  <span className="text-small font-bold">{n > 0 ? n.toLocaleString("ar-EG") : "—"}</span>
                  <HomeIcon size={14} />
                </span>
              </>
            );
            return (
              <li key={s.id}>
                {n > 0 ? (
                  <a
                    className="flex items-center gap-3 rounded-[12px] px-3 py-2.5 text-small text-title transition-colors duration-150 hover:bg-brand-wash/60 hover:no-underline"
                    href={hrefFor(s)}
                  >
                    {body}
                  </a>
                ) : (
                  <span className="flex items-center gap-3 px-3 py-2.5 text-small text-faint">
                    {body}
                  </span>
                )}
              </li>
            );
          })}
        </ol>

        <div className="px-5 pt-3 pb-5 text-center">
          <a
            href={allHref}
            className="inline-flex items-center gap-2 rounded-full border border-brand/40 px-5 py-2 text-small font-semibold text-brand-deep no-underline transition-colors duration-150 hover:border-brand-deep hover:bg-brand-wash hover:no-underline"
          >
            عرض كلِّ المحافظات
            <ChevronIcon size={14} flipped />
          </a>
        </div>
      </div>
    </div>

    {/* نسبةُ المصدر واجبةُ ترخيصٍ لا زينة: الحدودُ من CAPMAS عبر OCHA COD-AB.
        وكانت تحت الخريطة فنُقلت تحت اللوحين معاً حين دخل المفتاحُ داخلَ اللوح. */}
    <p className="mt-3 text-micro text-faint">
      الحدودُ رسمية — المصدر CAPMAS عبر OCHA COD-AB.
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
