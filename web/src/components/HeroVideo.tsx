"use client";

import { useRef, useState } from "react";

/**
 * الفيديو التعريفيّ ومفتاحُ صوته.
 *
 * يبدأ صامتاً لأن المتصفّحات لا تسمح بالتشغيل التلقائي بصوت، ولأن صوتاً
 * يبدأ وحده عند فتح الصفحة عدوانٌ على الزائر. فالصوتُ اختيارٌ يطلبه بنفسه.
 *
 * وهذه أولُ جزيرةِ جافاسكربت في الواجهة: كان التناوبُ كلُّه بالـ CSS حتى لا
 * تعتمد الصفحةُ على المتصفّح. الثمنُ المدفوع هنا زرٌّ واحد لا يعمل قبل
 * الترطيب — ولا يتعطّل به شيء: الفيديو يعمل، والنصُّ كلُّه معروضٌ من الخادم،
 * وغايةُ ما يخسره زائرٌ بلا جافاسكربت هي الصوت.
 */
export function HeroVideo() {
  const video = useRef<HTMLVideoElement>(null);
  const [sound, setSound] = useState(false);

  function toggle() {
    const next = !sound;
    setSound(next);
    // التشغيلُ قد يكون توقّف، والنقرةُ إذنٌ من الزائر فلا يرفضه المتصفّح.
    if (next) void video.current?.play().catch(() => undefined);
  }

  return (
    <>
      <video
        ref={video}
        className="hero__video"
        src="/intro.mp4"
        autoPlay
        muted={!sound}
        loop
        playsInline
        preload="metadata"
        aria-label="فيديو تعريفيّ عن منصة مِلْك"
      />
      <button
        type="button"
        className="hero__sound"
        onClick={toggle}
        aria-pressed={sound}
      >
        <span aria-hidden="true">{sound ? "🔊" : "🔈"}</span>
        {sound ? "كتم الصوت" : "تشغيل الصوت"}
      </button>
    </>
  );
}
