"use client";

import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";

/** مدّةُ بقاء البانر قبل أن يبدأ الفيديو. */
const BANNER_MS = 9000;

/**
 * مسرحُ الواجهة: البانر والفيديو ومفتاحُ الصوت.
 *
 * **ولمَ صار الفيديو يقود التبديل بنفسه؟** كان التناوبُ مؤقّتاً أعمى في الـ CSS
 * يُظهر الفيديو ويُخفيه بينما هو يدور حلقةً مستقلّة، فالزائرُ يلتقطه من منتصفه
 * ولا يبلغ آخره أبداً. فصار البانرُ مدّةً ثابتة، ثم يبدأ الفيديو **من أوله**،
 * وحدثُ `ended` وحدَه هو الذي يُعيد البانر. فيُعرض كاملاً أو لا يُعرض.
 *
 * وبلا جافاسكربت يبقى البانرُ وحدَه: لا شيءَ ينكسر، والعنوانُ والنصُّ كلُّه
 * معروضٌ من الخادم كما كان.
 */
export function HeroVideo({ children }: { children?: ReactNode }) {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(false);
  const [sound, setSound] = useState(false);
  const [broken, setBroken] = useState(false);

  // التحميلُ المسبق لا يبدأ إلا مع جافاسكربت، ولا على اتصالٍ موفِّرٍ للبيانات:
  // الملفُّ ميغابايت ونصف، ولا يُنزَّل على من لن يراه أو لا يريد دفع ثمنه.
  useEffect(() => {
    const el = video.current;
    if (!el) return;
    const link = (navigator as { connection?: { saveData?: boolean; effectiveType?: string } })
      .connection;
    if (link?.saveData || /(^|-)2g$/.test(link?.effectiveType ?? "")) return;
    el.preload = "auto";
  }, []);

  useEffect(() => {
    if (broken || playing) return;
    if (window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return;
    const id = window.setTimeout(() => setPlaying(true), BANNER_MS);
    return () => window.clearTimeout(id);
  }, [broken, playing]);

  useEffect(() => {
    const el = video.current;
    if (!el) return;
    if (!playing) {
      el.pause();
      el.currentTime = 0;
      return;
    }
    el.currentTime = 0;
    void el.play().catch(() => setBroken(true));
  }, [playing]);

  const toggleSound = useCallback(() => {
    setSound((on) => !on);
  }, []);

  return (
    <section className={playing ? "hero hero--video" : "hero"}>
      {/*
        **نصُّ البانر لم يَعُد مطبوعاً فيه.** مُسح من الصورة (طمسٌ بـ OpenCV على
        قناعٍ بلون الحرف لا بمستطيلاتٍ عمياء)، وأُعيد بناؤه فوقها نصّاً حيّاً —
        فصار يُقرأ لقارئ الشاشة ولمحرّك البحث، ويُترجَم، ويُعدَّل بلا مصمّم،
        ويتحرّك. والصورةُ صارت مشهداً خالصاً.

        و`alt` فارغٌ عمداً: الصورةُ زينةٌ الآن لا معلومة، وما كانت تقوله يقوله
        النصُّ فوقها. ووصفُها مرةً أخرى تكرارٌ على قارئ الشاشة.
      */}
      <img
        className="hero__banner motion-safe:animate-drift"
        src="/banner.jpg"
        alt=""
        width={1672}
        height={941}
      />
      <video
        ref={video}
        className="hero__video"
        src="/intro.mp4"
        muted={!sound}
        playsInline
        preload="none"
        onEnded={() => setPlaying(false)}
        onError={() => setBroken(true)}
        aria-label="فيديو تعريفيّ عن منصة مِلْك"
      />

      {/* حجابٌ أبيضُ متدرّجٌ يضمن قراءةَ النصّ على كلِّ ما تحته. التفصيل في
          `globals.css` — وهو مقيسٌ على إضاءة الصورة لا مُقدَّر. */}
      <div className="hero__scrim" aria-hidden="true" />

      {/* **الطبقةُ الحيّة.** تختفي أثناء الفيديو كي لا تُغطّيه. */}
      <div
        className={[
          "pointer-events-none absolute inset-0 flex items-start justify-center",
          "px-6 pt-[7%] transition-opacity duration-500",
          playing ? "opacity-0" : "opacity-100",
        ].join(" ")}
      >
        {children}
      </div>

      <button
        type="button"
        className="hero__sound"
        onClick={toggleSound}
        aria-pressed={sound}
        tabIndex={playing ? 0 : -1}
      >
        <span aria-hidden="true">{sound ? "🔊" : "🔈"}</span>
        {sound ? "كتم الصوت" : "تشغيل الصوت"}
      </button>
    </section>
  );
}
