const ITEMS = [
  { href: "/", label: "تصفُّح" },
  { href: "/saved", label: "بحثي المحفوظ" },
  { href: "/messages", label: "رسائلي" },
  { href: "/account", label: "حسابي" },
] as const;

export function TabBar({ current }: { current: string }) {
  return (
    <nav className="tabbar" aria-label="التنقّل الرئيسي">
      {ITEMS.map((item) => (
        <a
          key={item.href}
          href={item.href}
          className={
            item.href === current
              ? "tabbar__item tabbar__item--current"
              : "tabbar__item"
          }
          aria-current={item.href === current ? "page" : undefined}
        >
          {item.label}
        </a>
      ))}
    </nav>
  );
}
