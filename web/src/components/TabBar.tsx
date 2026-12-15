// لا يُعرض رابطٌ إلى صفحةٍ غير قائمة: الرابطُ المكسور على سطحٍ يُفهرَس أسوأ من
// بندٍ معطَّل. والرسائلُ والحساب يُفتحان مع تذكرتيهما.
const ITEMS = [
  { href: "/", label: "تصفُّح", ready: true },
  { href: "/saved", label: "بحثي المحفوظ", ready: true },
  { href: "/messages", label: "رسائلي", ready: false },
  { href: "/account", label: "حسابي", ready: false },
] as const;

export function TabBar({ current }: { current: string }) {
  return (
    <nav className="tabbar" aria-label="التنقّل الرئيسي">
      {ITEMS.map((item) =>
        item.ready ? (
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
        ) : (
          <span
            key={item.href}
            className="tabbar__item tabbar__item--pending"
            aria-disabled="true"
          >
            {item.label}
          </span>
        ),
      )}
    </nav>
  );
}
