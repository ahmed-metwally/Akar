/** مُبدِّلُ اللغة — في موضعه من المرجع، ومعطَّلٌ حتى تُترجَم المنصة.
 *
 *  **تشغيلُه ليس زرّاً**: يقتضي إخراجَ كلِّ نصٍّ في الواجهة إلى ملفّ ترجمة،
 *  ومسارات `/ar` و`/en`، و`hreflang` لكلِّ صفحةٍ كي لا يتنافس النصّان في
 *  الفهرسة، وترجمةَ ما يأتي من الخادم — أسماءِ المراكز والتشطيب والأغراض.
 *  وأثقلُ منها كلِّها أنّ الاتجاه ينقلب: الواجهةُ مبنيةٌ على خصائصَ منطقية
 *  (`start`/`end`) فتنقلب وحدَها، لكنّ كلَّ شاشةٍ تحتاج نظرةً بالعين.
 *
 *  فيبقى في موضعه معطَّلاً: **من رآه عرف أنّ الإنجليزية قادمة، ولا يَعِد
 *  بنقرةٍ لا تفعل شيئاً.**
 */
export function LangSwitch() {
  return (
    <div
      className="flex items-center gap-1 text-micro font-semibold"
      role="group"
      aria-label="لغةُ الواجهة"
    >
      <span
        aria-current="true"
        className="rounded-[3px] bg-gold px-1.5 py-0.5 text-navy-deep"
      >
        ع
      </span>
      <span
        title="English — قريباً"
        aria-label="English — لم تُترجَم المنصة بعد"
        className="cursor-default rounded-[3px] px-1.5 py-0.5 text-navy-deep/50"
      >
        EN
      </span>
    </div>
  );
}
