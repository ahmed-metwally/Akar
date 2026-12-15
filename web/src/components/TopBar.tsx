const NAV = [
  { href: "/", label: "الرئيسية" },
  { href: "/listings", label: "الإعلانات" },
  { href: "/saved", label: "بحثي المحفوظ" },
] as const;

export function TopBar({ current }: { current: string }) {
  return (
    <header className="topnav">
      <div className="topnav__inner">
        <a className="topnav__brand" href="/">
          مِلْك
        </a>
        <span className="topnav__tagline">العقار من صاحبه إلى صاحبه</span>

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

        <span className="topnav__spacer" />
        <a className="btn btn--sm" href="/account">
          انشر عقارك
        </a>
      </div>
    </header>
  );
}
