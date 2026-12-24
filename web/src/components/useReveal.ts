"use client";

import { useEffect, useRef, useState } from "react";

/**
 * «ظهر العنصرُ في الشاشة» — خطّافٌ صغيرٌ فوق `IntersectionObserver`.
 *
 * **ولمَ لا حركةُ CSS وحدَها**: `animation-delay` يبدأ عدَّه لحظةَ تحميل
 * الصفحة، فحركةُ قسمٍ في منتصفها تنتهي كلُّها والقسمُ تحت الطيّ بألفِ بكسل —
 * فيصل إليه الزائرُ ساكناً وقد فاتته الحركةُ كلُّها.
 *
 * **ويُطلق مرّةً واحدةً ثم يفصل نفسَه**: إعادةُ الحركة كلّما مرّ المستخدمُ
 * صعوداً وهبوطاً إزعاجٌ لا حياة. و`rootMargin` السالبُ يؤخّر الإطلاق حتى يدخل
 * شيءٌ معتبرٌ من القسم لا حافّتُه العليا وحدَها.
 *
 * **ومن لا `IntersectionObserver` عنده يرى كلَّ شيءٍ ظاهراً فوراً**: الحركةُ
 * زينة، وغيابُها لا يحجب محتوى.
 *
 * ═══ و`armed` هو بيتُ القصيد ═══
 *
 * الإخفاءُ **لا يُكتب في HTML الخادم**. لو سلّمنا `opacity: 0` من الخادم لكان
 * النصُّ مخفياً عند كلِّ من لا تعمل عنده الجافاسكربت — والزاحفُ منهم أحياناً.
 * وMELK-0029 يبني حجّتَه كلَّها على أن تُقرأ الصفحةُ بلا جافاسكربت، وفحصُ
 * `check:ssr` يقيس النصَّ المرئيَّ لا الخام.
 *
 * فـ `armed` يبقى `false` في تصيير الخادم — الكلُّ ظاهر — ولا يصير `true` إلا
 * بعد أن يعمل الكود في المتصفّح. فالإخفاءُ لا يحدث إلا حيث يُضمن الإظهار.
 */
export function useReveal<T extends Element>(margin = "-12% 0px -12% 0px") {
  const ref = useRef<T | null>(null);
  const [shown, setShown] = useState(false);
  const [armed, setArmed] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    if (
      typeof IntersectionObserver !== "function" ||
      (typeof matchMedia === "function" &&
        matchMedia("(prefers-reduced-motion: reduce)").matches)
    ) {
      setShown(true);
      return;
    }
    // يُسلَّح أوّلاً ثم يُرصَد: فإن كان القسمُ ظاهراً سلفاً أطلق المراقبُ فوراً.
    setArmed(true);
    const io = new IntersectionObserver(
      (entries) => {
        for (const e of entries) {
          if (e.isIntersecting) {
            setShown(true);
            io.disconnect();
          }
        }
      },
      { rootMargin: margin },
    );
    io.observe(el);
    return () => io.disconnect();
  }, [margin]);

  return { ref, shown, armed };
}
