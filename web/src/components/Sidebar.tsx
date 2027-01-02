"use client";

import { useEffect, useState } from "react";
import { useT } from "@/lib/i18n/client";
import { BookmarkIcon, ChevronIcon, GridIcon, UserIcon } from "./icons";

const NAV = [
  { href: "/listings", label: "تصفح الإعلانات", Icon: GridIcon, ready: true },
  { href: "/saved", label: "بحثي المحفوظ", Icon: BookmarkIcon, ready: true },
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
  const { t, href: local } = useT();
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
    // **الطيُّ حالةٌ على الأب تقرؤها الأبناء** — `group-data-rail:` بدل
    // تتابعٍ في CSS. فالشرطُ يُقرأ في موضع العنصر نفسِه لا في ورقةٍ بعيدة.
    <aside
      data-rail={railed || undefined}
      style={{ ["--sidebar-w" as string]: railed ? "68px" : undefined }}
      className={[
        "group sticky top-(--topbar-h) self-stretch overflow-y-auto",
        "w-(--sidebar-w) flex-[0_0_var(--sidebar-w)] max-h-[calc(100dvh-var(--topbar-h))]",
        "border-s border-hair bg-surface pt-[18px] pb-6",
        "[scrollbar-width:thin] transition-[width,flex-basis] duration-[240ms]",
      ].join(" ")}
    >
      <div className="mb-4 flex items-center justify-between border-b border-hair px-[18px] pb-3.5 group-data-rail:justify-center group-data-rail:px-0">
        <p className="text-[12.5px] font-bold tracking-[.03em] text-muted group-data-rail:hidden">
          {t("التنقل")}
        </p>
        <button
          type="button"
          className="inline-flex h-[30px] w-[30px] cursor-pointer items-center justify-center rounded-[9px] border border-hair bg-surface text-muted transition-[background,color,border-color] duration-150 hover:border-accent hover:bg-chip hover:text-ink focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent"
          onClick={toggleRail}
          aria-expanded={!railed}
          aria-label={railed ? t("توسيع القائمة الجانبية") : t("طي القائمة الجانبية")}
          title={railed ? t("توسيع القائمة") : t("طي القائمة")}
        >
          <ChevronIcon flipped={railed} />
        </button>
      </div>

      <nav className="mb-[22px] px-[18px] group-data-rail:px-2.5" aria-label={t("تنقل الباحث")}>
        <p className="mb-[9px] text-[10.5px] font-bold uppercase tracking-[.05em] text-faint group-data-rail:hidden">
          {t("الباحث")}
        </p>
        {NAV.map(({ href, label, Icon, ready }) =>
          ready ? (
            <a
              key={href}
              href={local(href)}
              data-current={href === current || undefined}
              className={[
                "relative flex items-center gap-2.5 rounded-pill px-[11px] py-[9px] text-sm transition-[background,color] duration-150 group-data-rail:justify-center group-data-rail:px-0 group-data-rail:py-[11px]",
                "hover:bg-chip hover:text-ink hover:no-underline",
                href === current
                  ? // شريطُ الصفحة الحالية على الحافة الداخلية، و`start-` تتبع الاتجاه
                    "bg-accent-wash font-bold text-accent-dark " +
                    "after:absolute after:-start-[11px] after:top-[7px] after:bottom-[7px] " +
                    "after:w-[3px] after:rounded-[3px] after:bg-accent after:content-['']"
                  : "text-ink",
              ].join(" ")}
              aria-current={href === current ? "page" : undefined}
              title={t(label)}
            >
              <Icon />
              <span className="flex-1 group-data-rail:hidden">{t(label)}</span>
            </a>
          ) : (
            <span
              key={href}
              data-pending
              className={["relative flex items-center gap-2.5 rounded-pill px-[11px] py-[9px] text-sm transition-[background,color] duration-150 group-data-rail:justify-center group-data-rail:px-0 group-data-rail:py-[11px]", "cursor-default text-faint"].join(" ")}
              aria-disabled="true"
              title={t("{label} — قريبا", { label: t(label) })}
            >
              <Icon />
              <span className="flex-1 group-data-rail:hidden">{t(label)}</span>
              <em className="rounded-full border border-hair bg-surface-sunken px-[7px] py-0.5 text-[10px] font-bold not-italic tracking-[.03em] text-faint group-data-rail:hidden">
                {t("قريبا")}
              </em>
            </span>
          ),
        )}
      </nav>

      <div className="mb-[22px] px-[18px] group-data-rail:px-2.5">
        <p className="rounded-card bg-surface-sunken p-3 text-[12px] leading-[1.7] text-muted group-data-rail:hidden">
          {t("الاكتمال يعرض ولا يرتب: الخاصية الغائبة تكتب «غير متوفر»، ولا يتغير بها ترتيب النتائج.")}
        </p>
      </div>
    </aside>
  );
}
