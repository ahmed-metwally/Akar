"use client";

import { useState } from "react";

/**
 * مشاركةُ رابط الإعلان.
 *
 * **ويعمل بلا شبكةٍ ولا حساب**: `navigator.share` حيث وُجد، وإلا نسخٌ إلى
 * الحافظة. ولا يُعرض وعدٌ لا يُنفَّذ — بخلاف زرِّ الحفظ الذي تُرك حتى تفتح
 * `/saved` (تذكرة 13).
 *
 * **وجزيرةُ عميلٍ صغيرة**: البطاقةُ تبقى مُسلَّمةً من الخادم كما يفحص
 * `check-server-rendered.sh`، وهذا وحدَه يعمل في المتصفح.
 */
export function ShareButton({ href, label }: { href: string; label: string }) {
  const [done, setDone] = useState(false);

  async function share() {
    const url = new URL(href, window.location.origin).toString();
    try {
      if (navigator.share) {
        await navigator.share({ title: label, url });
        return;
      }
      await navigator.clipboard.writeText(url);
      setDone(true);
      window.setTimeout(() => setDone(false), 1600);
    } catch {
      // إلغاءُ المستخدم للمشاركة ليس عطباً، ولا يُقال له شيء.
    }
  }

  return (
    <button
      type="button"
      className="lcard__share"
      onClick={share}
      aria-label="مشاركة الإعلان"
    >
      {done ? "نُسخ" : "مشاركة"}
    </button>
  );
}
