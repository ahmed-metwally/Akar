"use client";

import { useState } from "react";
import { revealContact, type ContactChannel } from "@/lib/api/client";
import { useT } from "@/lib/i18n/client";
import { PhoneIcon, WhatsAppIcon } from "./icons";

/**
 * التواصلُ عبر واتساب أو مكالمة — زرّان بجوار بعضهما، والرقمُ واحد (تذكرة 292).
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
  const { t, href: local } = useT();
  const [busy, setBusy] = useState(false);

  // لا رقمَ للإعلان: لا واتساب ولا اتصال — ولا وعدَ بمراسلةٍ غيرِ مبنيّة.
  if (!whatsapp) {
    return (
      <a className="lcard__cta" href={href}>
        {t("التفاصيل")}
      </a>
    );
  }

  async function open(channel: ContactChannel) {
    setBusy(true);
    try {
      const reveal = await revealContact(id, channel);
      if (reveal.ok) {
        // المكالمةُ يفتحها تطبيقُ الهاتف في نفس النافذة؛ وواتساب في نافذةٍ جديدة.
        if (channel === "call") window.location.href = reveal.url;
        else window.open(reveal.url, "_blank", "noopener,noreferrer");
        return;
      }
      // **التسجيلُ ثم العودةُ إلى الإعلان**، لا إلى الرئيسية: من ضغط «واتساب»
      // أو «اتصال» يريد هذا الإعلانَ بعينه. وما عدا ذلك يُفتح الإعلانُ بلا رسالةِ عطب.
      window.location.href =
        reveal.reason === "unauthenticated"
          ? local(`/register?next=${encodeURIComponent(href)}`)
          : href;
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="lcard__contact">
      <button type="button" className="lcard__wa" onClick={() => open("whatsapp")} disabled={busy}>
        <WhatsAppIcon size={18} />
        <span>{t("واتساب")}</span>
      </button>
      <button type="button" className="lcard__call" onClick={() => open("call")} disabled={busy}>
        <PhoneIcon size={18} />
        <span>{t("اتصال")}</span>
      </button>
    </div>
  );
}
