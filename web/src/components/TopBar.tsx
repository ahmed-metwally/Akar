import { HeartIcon, HomeIcon, UserIcon } from "./icons";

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
      data-current={current || undefined}
      className={[
        // الحدُّ موجودٌ دائماً وشفّافٌ في غير الحالي، وإلا قفز الشريطُ
        // ثلاثَ بكسلاتٍ كلَّما انتقل المستخدم.
        "border-b-2 px-3 py-5 text-small text-muted",
        "hover:text-title hover:no-underline",
        current ? "border-gold font-semibold text-title" : "border-transparent",
      ].join(" ")}
    >
      {label}
    </a>
  );
}

/* **الهيدرُ أبيضُ لا كحليّ** (قرارُ مالك المنتج، 22 ديسمبر 2026: تقليلُ
          الكحليِّ في الصفحة). والكحليُّ باقٍ حبراً وفي الذيل وحدَه مرساةً —
          لوحٌ كحليٌّ بعرض الشاشة في أعلى كلِّ صفحةٍ كان أثقلَ ما فيها.

          والخيطُ السفليُّ ضروريٌّ الآن: الهيدرُ الأبيضُ الملتصقُ فوق أرضيةٍ
          فاتحةٍ يذوب فيها عند التمرير بغير حدٍّ يفصله. */
export function TopBar({ current }: { current: string }) {
  return (
    <header
      data-topnav
      className="sticky top-0 z-40 border-b border-hair bg-paper"
    >
      <div className="mx-auto flex max-w-[1180px] items-stretch gap-6 ps-6 min-h-(--topbar-h)">
        <a
          className="flex items-center gap-3 self-center hover:no-underline"
          href="/"
        >
          {/* **الشعارُ في مربّعٍ ذهبيٍّ مصمت** — علامةُ المرجع الأولى. ومربّعٌ
              ملوّنٌ يثبت العلامةَ على أيِّ أرضيةٍ أتت، بخلاف أيقونةٍ عائمةٍ
              تذوب في الداكن. */}
          {/* **لوحةٌ ذهبيةٌ تحمل العلامةَ كلَّها** — أيقونةً واسماً وسطراً
              تحته — لا أيقونةً ذهبيةً بجوار نصٍّ أبيض. واللوحةُ المصمتةُ
              تُثبّت العلامةَ على أيِّ أرضيةٍ أتت، وهي علامةُ المرجع. */}
          <span className="flex items-center gap-2.5 rounded-card bg-gold px-3.5 py-2 text-navy-deep">
            <HomeIcon size={24} />
            <span className="flex flex-col leading-none">
              <span className="font-display text-title font-bold">مِلْك</span>
              <span className="mt-1 text-[0.625rem] font-semibold">
                عقارك .. من صاحبه
              </span>
            </span>
          </span>
        </a>

        {/* `mx-auto` على القائمة وحدَها تدفعها إلى الوسط وتترك العلامةَ
            والأزرارَ على الطرفين — بلا عنصرٍ فارغٍ للمباعدة. */}
        <nav
          className="mx-auto flex min-w-0 flex-wrap items-center justify-center gap-x-2 gap-y-1"
          aria-label="التنقّل الرئيسي"
        >
          {NAV.map((item) => (
            <NavLink
              key={item.href}
              href={item.href}
              label={item.label}
              current={item.href === current}
            />
          ))}
        </nav>

        <div className="flex items-stretch gap-5">
          <a
            className="inline-flex items-center gap-[7px] text-sm text-muted hover:text-title hover:no-underline"
            href="/saved"
          >
            <HeartIcon />
            المفضّلة
          </a>
          {/* **الزرُّ يلتصق بأعلى الهيدر ويمتدّ إلى أسفله** — لا يطفو في
              وسطه. وهو في المرجع كتلةٌ ذهبيةٌ كاملةُ الارتفاع، فتُقرأ امتداداً
              للشريط الذهبيِّ فوقها لا زرّاً صغيراً عائماً. */}
          <a
            className="-my-px inline-flex items-center gap-2 self-stretch bg-gold px-7 text-small font-bold tracking-[0.06em] text-navy-deep hover:bg-gold-lift hover:no-underline focus-visible:outline-2 focus-visible:-outline-offset-2 focus-visible:outline-navy-deep"
            href="/account"
          >
            <UserIcon />
            دخول / تسجيل
          </a>
        </div>
      </div>
    </header>
  );
}
