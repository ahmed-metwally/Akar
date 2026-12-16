"use client";

import { useEffect, useState } from "react";
import { BookmarkIcon, ChatIcon, ChevronIcon, GridIcon, UserIcon } from "./icons";

const NAV = [
  { href: "/listings", label: "تصفُّح الإعلانات", Icon: GridIcon, ready: true },
  { href: "/saved", label: "بحثي المحفوظ", Icon: BookmarkIcon, ready: true },
  { href: "/messages", label: "رسائلي", Icon: ChatIcon, ready: false },
  { href: "/account", label: "حسابي", Icon: UserIcon, ready: true },
] as const;

/**
 * القائمةُ الجانبية: **تنقُّلٌ وحدَه**.
 *
 * **وكانت تحمل المرشِّحات، فحُذفت منها.** كان شريطُ الواجهة يسأل عن المركز
 * والنوع والميزانية، وتسألها هي كذلك — **فظهر السطحان على شاشةٍ واحدة**، ولا
 * يعرف الزائرُ أيَّهما يعمل ولا أيَّهما يَصدُق إن اختلفا. فصار سطحُ التصفية
 * واحداً: `FilterBar` فوق النتائج.
 */
export function Sidebar({ current }: { current: string }) {
  const [railed, setRailed] = useState(false);

  useEffect(() => {
    try {
      setRailed(window.localStorage.getItem("melk.sidebar.railed") === "1");
    } catch {
      /* المتصفّحُ قد يمنع التخزين — الطيُّ تفصيلٌ لا يستحقّ تعطُّلَ القائمة */
    }
  }, []);

  function toggleRail() {
    setRailed((on) => {
      const next = !on;
      try {
        window.localStorage.setItem("melk.sidebar.railed", next ? "1" : "0");
      } catch {
        /* كما سبق */
      }
      return next;
    });
  }


  return (
    <aside className={railed ? "sidebar sidebar--rail" : "sidebar"}>
      <div className="sidebar__head">
        <p className="sidebar__brand">التنقُّل</p>
        <button
          type="button"
          className="sidebar__toggle"
          onClick={toggleRail}
          aria-expanded={!railed}
          aria-label={railed ? "توسيع القائمة الجانبية" : "طيّ القائمة الجانبية"}
          title={railed ? "توسيع القائمة" : "طيّ القائمة"}
        >
          <ChevronIcon flipped={railed} />
        </button>
      </div>

      <nav className="sidebar__group" aria-label="تنقّل الباحث">
        <p className="sidebar__label">الباحث</p>
        {NAV.map(({ href, label, Icon, ready }) =>
          ready ? (
            <a
              key={href}
              href={href}
              className={
                href === current ? "sidebar__item sidebar__item--current" : "sidebar__item"
              }
              aria-current={href === current ? "page" : undefined}
              title={label}
            >
              <Icon />
              <span className="sidebar__text">{label}</span>
            </a>
          ) : (
            <span
              key={href}
              className="sidebar__item sidebar__item--pending"
              aria-disabled="true"
              title={`${label} — قريباً`}
            >
              <Icon />
              <span className="sidebar__text">{label}</span>
              <em className="sidebar__soon">قريباً</em>
            </span>
          ),
        )}
      </nav>

      <div className="sidebar__group">
        <p className="sidebar__note">
          الاكتمالُ يُعرض ولا يُرتِّب: الخاصيةُ الغائبة تُكتب «غير متوفر»، ولا
          يتغيّر بها ترتيبُ النتائج.
        </p>
      </div>
    </aside>
  );
}
