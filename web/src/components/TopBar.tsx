import { HeartIcon, HomeIcon, UserIcon } from "./icons";

const NAV = [
  { href: "/", label: "الرئيسية" },
  { href: "/listings", label: "بحث متقدم" },
  { href: "/about", label: "عن مِلْك" },
  { href: "/services", label: "خدماتنا" },
  { href: "/blog", label: "المدوّنة" },
  { href: "/contact", label: "تواصل معنا" },
] as const;

export function TopBar({ current }: { current: string }) {
  return (
    <header className="topnav">
      <div className="topnav__inner">
        <a className="brandmark" href="/">
          <span className="brandmark__icon">
            <HomeIcon size={30} />
          </span>
          <span className="brandmark__text">
            <span className="brandmark__name">مِلْك</span>
            <span className="brandmark__tag">عقارك .. من صاحبه</span>
          </span>
        </a>

        <nav className="topnav__links" aria-label="التنقّل الرئيسي">
          {NAV.map((item) => (
            <a
              key={item.href}
              href={item.href}
              className={
                item.href === current
                  ? "topnav__link topnav__link--current"
                  : "topnav__link"
              }
              aria-current={item.href === current ? "page" : undefined}
            >
              {item.label}
            </a>
          ))}
        </nav>

        <div className="topnav__aside">
          <a className="topnav__fav" href="/saved">
            <HeartIcon />
            البحثُ المحفوظ
          </a>
          <span className="topnav__rule" aria-hidden="true" />
          <a className="btn btn--sm" href="/account">
            <UserIcon />
            دخول / تسجيل
          </a>
        </div>
      </div>
    </header>
  );
}
