"use client";

import { useState } from "react";

import type { AreaNode } from "@/lib/api/areas";
import { useT } from "@/lib/i18n/client";
import { PinIcon } from "./icons";

/**
 * اختيارُ الموضع على مستويين: المحافظةُ ثم المركز.
 *
 * ═══ ولماذا مستويان لا قائمةٌ واحدة ═══
 *
 * الشجرةُ صارت **365 مركزاً وقسماً** في 27 محافظة. وقائمةٌ منسدلةٌ واحدة بـ365
 * خياراً ليست قائمةً يختار منها إنسان: تمريرٌ لا ينتهي، وأسماءٌ تتكرّر بين
 * المحافظات («قسم أول»، «المنشية») فلا يعرف الناظرُ أيَّها يقصد.
 *
 * والمستويان يحلّان الاثنين: المحافظةُ 27 خياراً يعرفها كلُّ مصري، والمركزُ
 * أبناؤها وحدَهم — بين اثنين وسبعة عشر.
 *
 * ═══ والتعاقبُ طبقتان، لا واحدة ═══
 *
 * **كان خادمياً وحدَه**: اختيارُ المحافظة يُرسل النموذجَ فتعود الصفحةُ ومعها
 * مراكزُها. وهو صحيحٌ على صفحة النتائج التي تُرسل إلى نفسِها — **وميّتٌ على
 * الرئيسية**، لأن نموذجَها يُرسل إلى `/listings` فلا تعود إليها محافظةٌ قطّ.
 * فبقيت منسدلةُ المركز هناك معطَّلةً أبداً تقول «اختر المحافظة أولاً» بعد أن
 * اختِيرت.
 *
 * فصارت طبقتين: `markazesByGov` يحمل مراكزَ مصر كلَّها مُجمَّعةً، فيتعاقب
 * الحقلان **في المتصفّح بلا دورة**. ومن لا جافاسكربت عنده يختار محافظتَه
 * ويضغط بحث، فيصل إلى `/listings` حيث التعاقبُ الخادميُّ على حاله — ولا يبقى
 * أحدٌ أمام قائمةٍ لا تُفتح.
 *
 * ومن لا يُمرِّر `markazesByGov` (شريطُ الترشيح) يبقى على السلوك الأول حرفاً.
 *
 * ═══ والمُرسَلُ `area_id` لا الاسم ═══
 *
 * اسمُ المركز **لا يُعرِّف مركزاً** في مصر كلِّها: «الرياض» قريةٌ في أكثر من
 * مركز، و«قسم أول» في كل مدينة. والمعرّفُ الثابت (`EG1305`) يُميّزه، والترشيحُ
 * عليه يشمل العقدةَ وما تحتها — فاختيارُ المحافظة وحدَها يُرجع كلَّ مراكزها.
 */
export function AreaPicker({
  governorates,
  markazes,
  markazesByGov,
  governorate,
  areaId,
  idPrefix,
}: {
  governorates: readonly AreaNode[];
  /** أبناءُ المحافظة المختارة، كما صيّرها الخادم. فارغةٌ حين لا محافظةَ بعد. */
  markazes: readonly AreaNode[];
  /** مراكزُ مصر كلُّها مُجمَّعةً بالمحافظة. يُمرَّر حيث لا تعود الصفحةُ إلى
   *  نفسِها، فيتعاقب الحقلان في المتصفّح. وبدونه السلوكُ الخادميُّ كما كان. */
  markazesByGov?: Readonly<Record<string, readonly AreaNode[]>>;
  governorate?: string;
  areaId?: string;
  idPrefix: string;
}) {
  const { t, locale } = useT();
  const placeName = (node: AreaNode) => (locale === "en" ? node.name_en : node.name_ar);
  const govId = `${idPrefix}-gov`;
  const areaFieldId = `${idPrefix}-area`;

  // الحالةُ الابتدائيةُ من الخادم، فيُطابق ما يُصيَّر ما يُرطَّب.
  const [gov, setGov] = useState(governorate ?? "");
  const [area, setArea] = useState(areaId ?? "");
  const options = markazesByGov ? (markazesByGov[gov] ?? []) : markazes;

  // **شكلُ الحقل واحدٌ في كلِّ الصفحة**: كان هذان الحقلان على أصناف BEM
  // القديمة (`field`/`select`) بينما جيرانُهما في صفِّ البحث على Tailwind —
  // فاختلف الارتفاعُ والحشوُ وموضعُ التسمية داخل الصفِّ الواحد. وهو أظهرُ
  // تنافرٍ في الواجهة: حقلان بتنسيقٍ وثلاثةٌ بآخر، جنباً إلى جنب.
  //
  // والتسميةُ مخفيّةٌ للقارئ الآليِّ وحدَه (`sr-only`) كبقية الحقول: تسميةٌ
  // ظاهرةٌ فوق حقلين من خمسةٍ تكسر الصفَّ ولا تُفيد — والخيارُ الأولُ في كلِّ
  // منسدلةٍ يقول ما هي («كلُّ المحافظات»).
  const FIELD =
    "flex min-h-12 min-w-0 flex-1 items-center gap-2 rounded-card border border-edge" +
    " bg-paper px-3 text-faint has-[select:disabled]:bg-mist";
  const SELECT =
    "w-full min-w-0 cursor-pointer border-0 bg-transparent py-2 text-body text-ink" +
    " outline-none disabled:cursor-not-allowed disabled:text-faint";

  return (
    <>
      <label className={FIELD} htmlFor={govId}>
        <PinIcon />
        <span className="sr-only">{t("المحافظة")}</span>
        <select
          id={govId}
          name="gov"
          className={SELECT}
          value={gov}
          onChange={(e) => {
            setGov(e.target.value);
            // المركزُ المختارُ يسقط مع محافظته: «أبوكبير» تحت الشرقية لا تبقى
            // مُختارةً وقد صارت المحافظةُ أسوان.
            setArea("");
          }}
        >
          <option value="">{t("كل المحافظات")}</option>
          {governorates.map((g) => (
            <option key={g.id} value={g.id}>{placeName(g)}</option>
          ))}
        </select>
      </label>

      <label className={FIELD} htmlFor={areaFieldId}>
        <span className="sr-only">{t("المركز")}</span>
        {/*
          مُعطَّلٌ قبل اختيار المحافظة، لا مخفيّ: الحقلُ المخفيُّ يُفاجئ من يبحث
          عنه، والمُعطَّلُ يقول لماذا لا يعمل.
        */}
        <select
          id={areaFieldId}
          name="area_id"
          className={SELECT}
          value={area}
          onChange={(e) => setArea(e.target.value)}
          disabled={options.length === 0}
        >
          <option value="">
            {options.length === 0 ? t("اختر المحافظة أولا") : t("كل المراكز")}
          </option>
          {options.map((m) => (
            <option key={m.id} value={m.id}>{placeName(m)}</option>
          ))}
        </select>
      </label>
    </>
  );
}
