const NAV = [
  { href: "/", label: "الواجهة" },
  { href: "/listings", label: "الإعلانات" },
  { href: "/saved", label: "بحثي المحفوظ" },
] as const;

export function TopBar({ current }: { current: string }) {
  return (
    <header className="topbar">
      <a className="topbar__brand" href="/">
        مِلْك
      </a>
      <span className="topbar__tagline">العقار من صاحبه إلى صاحبه</span>

      <nav className="topbar__nav" aria-label="التنقّل الرئيسي">
        {NAV.map((item) => (
          <a
            key={item.href}
            href={item.href}
            className={
              item.href === current
                ? "topbar__link topbar__link--current"
                : "topbar__link"
            }
            aria-current={item.href === current ? "page" : undefined}
          >
            {item.label}
          </a>
        ))}
      </nav>

      <span className="topbar__spacer" />
      <span className="topbar__avatar" aria-hidden="true">
        أم
      </span>
    </header>
  );
}
