"use client";

import { useEffect, useState } from "react";
import { useT } from "@/lib/i18n/client";
import { HeartIcon, HomeIcon, ShareIcon } from "./icons";

const STORE = "melk:saved-listings";

function read(): string[] {
  try {
    const raw = window.localStorage.getItem(STORE);
    return Array.isArray(JSON.parse(raw ?? "[]")) ? JSON.parse(raw ?? "[]") : [];
  } catch {
    // حافظةٌ مقفلةٌ أو ممتلئة: الحفظُ ميزةٌ مُيسِّرة، فسقوطُها لا يُسقط بطاقة.
    return [];
  }
}

/**
 * أدواتُ البطاقة: حفظٌ · مشابهٌ · مشاركة.
 *
 * **والحفظُ في هذا المتصفح وحدَه.** لا حسابَ يحمله بعد، فالصراحةُ أن يُقال
 * ذلك في عنوان الزرّ لا أن يُوهَم المستخدمُ بحفظٍ يتبعه إلى جهازٍ آخر.
 *
 * **وجزيرةُ عميلٍ صغيرة**: البطاقةُ تبقى مُسلَّمةً من الخادم كما يفحص
 * `check-server-rendered.sh`، وهذه وحدَها تعمل في المتصفح.
 */
export function CardTools({
  id,
  href,
  label,
  similarHref,
}: {
  id: string;
  href: string;
  label: string;
  similarHref: string;
}) {
  const { t } = useT();
  const [saved, setSaved] = useState(false);
  const [copied, setCopied] = useState(false);

  // **يُقرأ بعد التركيب لا في أولِ رسم**: `localStorage` غيرُ موجودةٍ على
  // الخادم، وقراءتُها في الرسم الأول تجعل المُسلَّمَ يختلف عمّا يُركّب.
  useEffect(() => setSaved(read().includes(id)), [id]);

  function toggle() {
    const next = saved ? read().filter((x) => x !== id) : [...read(), id];
    try {
      window.localStorage.setItem(STORE, JSON.stringify(next));
    } catch {
      return;
    }
    setSaved(!saved);
  }

  async function share() {
    const url = new URL(href, window.location.origin).toString();
    try {
      if (navigator.share) {
        await navigator.share({ title: label, url });
        return;
      }
      await navigator.clipboard.writeText(url);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      // إلغاءُ المستخدم للمشاركة ليس عطباً، ولا يُقال له شيء.
    }
  }

  return (
    <div className="lcard__tools">
      <button
        type="button"
        className={`lcard__tool${saved ? " is-on" : ""}`}
        onClick={toggle}
        aria-pressed={saved}
        aria-label={saved ? t("إزالة من المحفوظ في هذا المتصفح") : t("حفظ في هذا المتصفح")}
      >
        <HeartIcon size={17} />
      </button>
      <a className="lcard__tool" href={similarHref} aria-label={t("عقارات مشابهة في نفس المركز")}>
        <HomeIcon size={17} />
      </a>
      <button
        type="button"
        className="lcard__tool"
        onClick={share}
        aria-label={copied ? t("نسخ الرابط") : t("مشاركة الإعلان")}
      >
        <ShareIcon size={17} />
      </button>
    </div>
  );
}
