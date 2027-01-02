"use client";

import { useT } from "@/lib/i18n/client";
import { HeartIcon, HomeIcon } from "./icons";

const NAV = [
  { href: "/", label: "الرئيسية" },
  { href: "/listings", label: "بحث متقدم" },
  // **الخريطةُ وجهةٌ لا عرض** (تذكرة 269): من يبدأ بالمكان يبدأ منها —
  // يمسح حيّاً ويوازن أسعاراً قبل أن يعرف ما يبحث عنه. فموضعُها بعد البحث
  // مباشرةً، لا وسيطاً داخل صفحته.
  { href: "/map", label: "الخريطة" },
  { href: "/about", label: "عن مِلْك" },
  { href: "/services", label: "خدماتنا" },
  { href: "/blog", label: "المدونة" },
  { href: "/contact", label: "تواصل معنا" },
] as const;

/** الشريطُ الرئيسيّ — **شريطٌ أبيضُ مسطّحٌ بعرض الشاشة** (تذكرة 294): العلامةُ
 *  في طرف، والروابطُ نصّاً بلا أيقوناتٍ في الوسط، والمفضّلةُ والدخولُ في الطرف
 *  الآخر. والخطُّ السفليُّ الرفيعُ يفصله عن الصورة تحته بلا ظلٍّ ثقيل.
 */
export function TopBar({ current }: { current: string }) {
  const { t, href } = useT();
  return (
    <header data-topnav className="sticky top-0 z-40 border-b border-hair bg-paper">
      <div className="mx-auto flex max-w-[1320px] items-center gap-6 px-6 min-h-(--topbar-h)">
        {/* ═══ العلامة ═══ أيقونةٌ ثم الاسمُ بشِقَّيه يربطهما خيطٌ ذهبيّ. */}
        <a className="flex shrink-0 items-center gap-2.5 hover:no-underline" href={href("/")}>
          <span className="text-brand" aria-hidden="true"><HomeIcon size={30} /></span>
          <span className="flex items-center gap-2 leading-none">
            <span className="font-display text-[1.6rem] font-bold text-brand">مِلْك</span>
            <span className="h-5 w-px bg-amber-deep" aria-hidden="true" />
            <span className="font-display text-[1.6rem] font-bold tracking-wide text-title">MELK</span>
          </span>
        </a>

        {/* `mx-auto` على القائمة وحدَها تدفعها إلى الوسط. */}
        <nav
          className="mx-auto hidden min-w-0 items-center gap-x-7 lg:flex"
          aria-label={t("التنقل الرئيسي")}
        >
          {NAV.map((item) => (
            <NavLink
              key={item.href}
              href={href(item.href)}
              label={t(item.label)}
              current={item.href === current}
            />
          ))}
        </nav>

        <div className="ms-auto flex shrink-0 items-center gap-4 lg:ms-0">
          <a
            className="grid size-11 place-items-center rounded-full text-muted hover:bg-brand-wash hover:text-brand"
            href="/saved"
            aria-label={t("المفضلة")}
            title={t("المفضلة")}
          >
            <HeartIcon size={26} />
          </a>
          <span className="h-6 w-px bg-hair" aria-hidden="true" />
          <a
            className="text-[1.05rem] font-semibold text-brand hover:no-underline hover:text-brand-lift"
            href={href("/account")}
          >
            {t("دخول / تسجيل")}
          </a>
        </div>
      </div>
    </header>
  );
}

/** رابطُ تنقُّلٍ نصّيّ — والحاليُّ أغمقُ وأثقلُ لا مُسطَّر. */
function NavLink({
  href,
  label,
  current,
}: {
  href: string;
  label: string;
  current: boolean;
}) {
  return (
    <a
      href={href}
      aria-current={current ? "page" : undefined}
      className={[
        "py-5 text-[1.02rem] whitespace-nowrap hover:text-brand hover:no-underline",
        current ? "font-bold text-title" : "font-medium text-muted",
      ].join(" ")}
    >
      {label}
    </a>
  );
}
