import type { Purpose } from "@/lib/display";
import { purposeLabel } from "@/lib/display";

/**
 * القائمةُ الجانبية: التنقّل، ثم مرشِّحاتُ البحث.
 *
 * والفلترةُ على الغرض والمركز وحدهما (تذكرة 01 · §ت-11 · MELK-0011): نوعُ العقار
 * ونطاقُ السعر مؤجَّلان إلى طبقة §ت-18، وتُوسَّع الفلترةُ بمحرّكٍ معلن لا بإضافةِ
 * حقلٍ كلما خطر.
 */
export function Sidebar({
  current,
  purpose,
  markazOptions,
}: {
  current: string;
  purpose: Purpose;
  markazOptions: readonly string[];
}) {
  const links = [
    { href: "/listings", label: "تصفُّح الإعلانات", ready: true },
    { href: "/saved", label: "بحثي المحفوظ", ready: true },
    { href: "/messages", label: "رسائلي", ready: false },
    { href: "/account", label: "حسابي", ready: false },
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar__group">
        <p className="sidebar__label">الباحث</p>
        {links.map((link) =>
          link.ready ? (
            <a
              key={link.href}
              href={link.href}
              className={
                link.href === current
                  ? "sidebar__item sidebar__item--current"
                  : "sidebar__item"
              }
              aria-current={link.href === current ? "page" : undefined}
            >
              {link.label}
            </a>
          ) : (
            <span
              key={link.href}
              className="sidebar__item sidebar__item--pending"
              aria-disabled="true"
            >
              {link.label}
            </span>
          ),
        )}
      </div>

      <div className="sidebar__group">
        <p className="sidebar__label">الغرض</p>
        {(["sale", "rent"] as const).map((option) => (
          <a
            key={option}
            href={`/listings?purpose=${option}`}
            className={
              option === purpose
                ? "sidebar__item sidebar__item--current"
                : "sidebar__item"
            }
            aria-current={option === purpose ? "true" : undefined}
          >
            {purposeLabel(option)}
          </a>
        ))}
      </div>

      <div className="sidebar__group">
        <p className="sidebar__label">المركز</p>
        <label className="visually-hidden" htmlFor="sidebar-markaz">
          اختر المركز
        </label>
        <select
          id="sidebar-markaz"
          className="select"
          style={{ width: "100%" }}
          disabled={markazOptions.length === 0}
          defaultValue=""
        >
          <option value="">كل المراكز</option>
          {markazOptions.map((markaz) => (
            <option key={markaz} value={markaz}>
              {markaz}
            </option>
          ))}
        </select>
      </div>

      <div className="sidebar__group">
        <p className="sidebar__note">
          الاكتمالُ يُعرض ولا يُرتِّب: الخاصيةُ الغائبة تُكتب «غير متوفر»، ولا
          يتغيّر بها ترتيبُ النتائج.
        </p>
      </div>
    </aside>
  );
}
