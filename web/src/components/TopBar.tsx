import { HeartIcon, HomeIcon, UserIcon } from "./icons";
import { btnClass } from "./Btn";

const NAV = [
  { href: "/", label: "الرئيسية" },
  { href: "/listings", label: "بحث متقدم" },
  { href: "/about", label: "عن مِلْك" },
  { href: "/services", label: "خدماتنا" },
  { href: "/blog", label: "المدوّنة" },
  { href: "/contact", label: "تواصل معنا" },
] as const;

/** رابطُ تنقُّلٍ في الشريط العلوي.
 *
 *  **الحدُّ السفليُّ موجودٌ دائماً وشفّافٌ في غير الحالي** — ولو أُضيف عند
 *  الحالي وحدَه لقفز الشريطُ ثلاثةَ بكسلات كلَّما انتقل المستخدم.
 */
function NavLink({ href, label, current }: {
  href: string; label: string; current: boolean;
}) {
  return (
    <a
      href={href}
      aria-current={current ? "page" : undefined}
      data-current={current || undefined}
      className={[
        "border-b-[3px] px-3 py-6 text-[14.5px] text-brand",
        "hover:text-accent-dark hover:no-underline",
        current
          ? "border-accent font-bold text-accent-dark"
          : "border-transparent font-medium",
      ].join(" ")}
    >
      {label}
    </a>
  );
}

export function TopBar({ current }: { current: string }) {
  return (
    <header
      data-topnav
      className="sticky top-0 z-40 border-b border-hair bg-surface"
    >
      <div className="mx-auto flex max-w-[1280px] items-center gap-[22px] px-7 min-h-(--topbar-h)">
        <a className="flex items-center gap-2.5 hover:no-underline" href="/">
          <span className="flex text-accent">
            <HomeIcon size={30} />
          </span>
          <span className="flex flex-col leading-[1.15]">
            <span className="text-[25px] font-bold text-brand">مِلْك</span>
            {/* السطرُ الصغير تحت الاسم: وعدُ المنصة في أربع كلمات. */}
            <span className="text-[9.5px] tracking-[.02em] text-accent-dark">
              عقارك .. من صاحبه
            </span>
          </span>
        </a>

        {/* `mx-auto` على القائمة وحدَها تدفعها إلى الوسط وتترك العلامةَ
            والأزرارَ على الطرفين — بلا عنصرٍ فارغٍ للمباعدة. */}
        <nav className="mx-auto flex gap-1.5" aria-label="التنقّل الرئيسي">
          {NAV.map((item) => (
            <NavLink
              key={item.href}
              href={item.href}
              label={item.label}
              current={item.href === current}
            />
          ))}
        </nav>

        <div className="flex items-center gap-4">
          <a
            className="inline-flex items-center gap-[7px] text-sm text-brand hover:text-accent-dark hover:no-underline"
            href="/saved"
          >
            <HeartIcon />
            المفضّلة
          </a>
          <span className="h-[26px] w-px bg-hair-strong" aria-hidden="true" />
          <a className={btnClass("accent", "sm")} href="/account">
            <UserIcon />
            دخول / تسجيل
          </a>
        </div>
      </div>
    </header>
  );
}
