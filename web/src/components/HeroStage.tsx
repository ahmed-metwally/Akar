import type { ReactNode } from "react";

/**
 * مسرحُ الواجهة: البانرُ والطبقةُ الحيّةُ فوقه.
 *
 * ═══ ولمَ لا فيديوَ بعد اليوم ═══
 *
 * كان هنا فيديوٌ تعريفيٌّ يبدأ بعد تسع ثوانٍ من البانر ثم يعود. ونزعَه مالكُ
 * المنتج (٢٤ ديسمبر ٢٠٢٦). ومعه سقطت أسبابُ كون هذا المكوّن مكوّنَ عميل:
 * لا مؤقّتَ ولا حالةَ تشغيلٍ ولا مفتاحَ صوت — **فصار يُصيَّر على الخادم
 * كاملاً**، وهو خيرٌ على كلِّ حال: الشاشةُ الأولى تصل جاهزةً بلا جافاسكربت.
 *
 * ═══ والبانرُ مشهدٌ خالص ═══
 *
 * `alt` فارغٌ عمداً: ما كانت الصورةُ تقوله يقوله النصُّ فوقها، ووصفُها مرةً
 * أخرى تكرارٌ على قارئ الشاشة.
 */
export function HeroStage({ children }: { children?: ReactNode }) {
  return (
    <section className="hero">
      <img
        className="hero__banner motion-safe:animate-drift"
        src="/banner.jpg"
        alt=""
        width={1672}
        height={941}
      />

      {/* حجابٌ أبيضُ متدرّجٌ يضمن قراءةَ النصّ على كلِّ ما تحته. التفصيل في
          `globals.css` — وهو مقيسٌ على إضاءة الصورة لا مُقدَّر. */}
      <div className="hero__scrim" aria-hidden="true" />

      <div className="pointer-events-none absolute inset-0 flex items-start justify-center px-6 pt-[6%]">
        {children}
      </div>
    </section>
  );
}
