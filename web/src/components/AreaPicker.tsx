import type { AreaNode } from "@/lib/api/areas";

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

  return (
    <>
      <div className="field">
        <label className="field__label" htmlFor={govId}>المحافظة</label>
        <select id={govId} name="gov" className="select" defaultValue={governorate ?? ""}>
          <option value="">كلُّ المحافظات</option>
          {governorates.map((g) => (
            <option key={g.id} value={g.id}>{g.name_ar}</option>
          ))}
        </select>
      </div>

      <div className="field">
        <label className="field__label" htmlFor={areaFieldId}>المركز</label>
        {/*
          مُعطَّلٌ قبل اختيار المحافظة، لا مخفيّ: الحقلُ المخفيُّ يُفاجئ من يبحث
          عنه، والمُعطَّلُ يقول لماذا لا يعمل.
        */}
        <select
          id={areaFieldId}
          name="area_id"
          className="select"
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
      </div>
    </>
  );
}
