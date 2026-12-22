import type { AreaNode } from "@/lib/api/areas";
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
 * ═══ ويعمل بلا جافاسكربت ═══
 *
 * التعاقبُ **خادميّ لا متصفِّحيّ**: اختيارُ المحافظة يُرسل النموذج، فتعود
 * الصفحةُ ومعها مراكزُها. ولو بُني على جافاسكربت تملأ القائمةَ الثانية، لبقي
 * من لا تعمل عنده بقائمةٍ فارغة — وهي حالةٌ لا يراها من يبني ويراها من يستعمل.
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
  governorate,
  areaId,
  idPrefix,
}: {
  governorates: readonly AreaNode[];
  /** أبناءُ المحافظة المختارة. فارغةٌ حين لا محافظةَ بعد. */
  markazes: readonly AreaNode[];
  governorate?: string;
  areaId?: string;
  idPrefix: string;
}) {
  const govId = `${idPrefix}-gov`;
  const areaFieldId = `${idPrefix}-area`;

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
        <span className="sr-only">المحافظة</span>
        <select id={govId} name="gov" className={SELECT} defaultValue={governorate ?? ""}>
          <option value="">كلُّ المحافظات</option>
          {governorates.map((g) => (
            <option key={g.id} value={g.id}>{g.name_ar}</option>
          ))}
        </select>
      </label>

      <label className={FIELD} htmlFor={areaFieldId}>
        <span className="sr-only">المركز</span>
        {/*
          مُعطَّلٌ قبل اختيار المحافظة، لا مخفيّ: الحقلُ المخفيُّ يُفاجئ من يبحث
          عنه، والمُعطَّلُ يقول لماذا لا يعمل.
        */}
        <select
          id={areaFieldId}
          name="area_id"
          className={SELECT}
          defaultValue={areaId ?? ""}
          disabled={markazes.length === 0}
        >
          <option value="">
            {markazes.length === 0 ? "اختر المحافظة أولاً" : "كلُّ المراكز"}
          </option>
          {markazes.map((m) => (
            <option key={m.id} value={m.id}>{m.name_ar}</option>
          ))}
        </select>
      </label>
    </>
  );
}
