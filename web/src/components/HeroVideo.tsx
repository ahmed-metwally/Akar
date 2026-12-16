"use client";

import { useCallback, useEffect, useRef, useState } from "react";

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
export function HeroVideo() {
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
        نصُّ البانر مطبوعٌ داخل الصورة، فلا يقرؤه قارئُ الشاشة ولا محرّكُ البحث.
        ولأن MELK-0029 يبني حجّتَه على الفهرسة، يبقى العنوانُ نصّاً حيّاً مخفيّاً
        بصريّاً، ويحمل `alt` نفسَ ما في الصورة. وهذا تعويضٌ لا بديل.
      */}
      <h1 className="visually-hidden">
        مِلْك .. بوّابتك للعقار في الشرقية — ابحث، قارن، واحصل على أفضل فرصة لامتلاك
        أو إيجار أو بيع عقارك بدون وسيط نهائياً
      </h1>
      <img
        className="hero__banner"
        src="/banner.jpg"
        alt="مِلْك .. بوّابتك للعقار في الشرقية. ابحث، قارن، واحصل على فرصة لامتلاك عقارك المثالي. توثيقُ الملكية وضمانُ الحقوق · معلوماتٌ موثوقة وقراراتٌ أفضل · تجربةُ بحثٍ سهلةٌ وسريعة."
        width={1920}
        height={720}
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
