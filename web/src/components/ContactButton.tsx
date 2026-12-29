"use client";

import { useState } from "react";
import { revealWhatsApp } from "@/lib/api/client";
import { WhatsAppIcon } from "./icons";

/**
 * التواصلُ عبر واتساب.
 *
 * **والرقمُ لا يصل البطاقةَ قطّ.** البطاقةُ تحمل «للإعلان رقمٌ» (نعم/لا، MELK-0056)، والرقمُ
 * يُطلب عند الضغط من مسارٍ **خلف المصادقة** — فلا يُرسَل رقمُ المالك إلى كلِّ
 * زائرٍ في الفهرس، وهو بعينه الخيارُ الذي رفضه MELK-0008: «عرضُ الرقم للجميع
 * عند النشر».
 *
 * **ولمَ مسجَّلٌ وحدَه** (قرارُ مالك المنتج، ٢٩ ديسمبر): القرارُ يحفظ «أن لا
 * يتصل بالمالك ستون غريباً في منتصف الليل»، والتسجيلُ هو ما يجعل ذلك قابلاً
 * للقياس — ويُغذّي ميتاداتا الكشف السلوكي (MELK-0003) بلا نصِّ محادثة.
 */
export function ContactButton({
  id,
  href,
  whatsapp,
}: {
  id: string;
  href: string;
  whatsapp: boolean;
}) {
  const [busy, setBusy] = useState(false);

  // لا رقمَ للإعلان: لا زرَّ واتساب — ولا وعدَ بمراسلةٍ غيرِ مبنيّة.
  if (!whatsapp) {
    return (
      <a className="lcard__cta" href={href}>
        التفاصيل
      </a>
    );
  }

  async function open() {
    setBusy(true);
    try {
      const reveal = await revealWhatsApp(id);
      if (reveal.ok) {
        window.open(reveal.url, "_blank", "noopener,noreferrer");
        return;
      }
      // **التسجيلُ ثم العودةُ إلى الإعلان**، لا إلى الرئيسية: من ضغط «واتساب»
      // يريد هذا الإعلانَ بعينه. وما عدا ذلك يُفتح الإعلانُ بلا رسالةِ عطب.
      window.location.href =
        reveal.reason === "unauthenticated"
          ? `/register?next=${encodeURIComponent(href)}`
          : href;
    } finally {
      setBusy(false);
    }
  }

  return (
    <button type="button" className="lcard__wa" onClick={open} disabled={busy}>
      <WhatsAppIcon size={18} />
      <span>واتساب</span>
    </button>
  );
}
