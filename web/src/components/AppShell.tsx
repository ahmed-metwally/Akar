import type { ReactNode } from "react";
import type { Purpose } from "@/lib/display";
import { Sidebar } from "./Sidebar";
import { TopBar } from "./TopBar";

export function AppShell({
  current,
  purpose,
  markazOptions,
  crumb,
  toolbar,
  children,
}: {
  current: string;
  purpose: Purpose;
  markazOptions: readonly string[];
  crumb: string;
  toolbar?: ReactNode;
  children: ReactNode;
}) {
  return (
    <>
      <TopBar current={current} />
      <div className="shell">
        <Sidebar
          current={current}
          purpose={purpose}
          markazOptions={markazOptions}
        />
        <div className="main">
          <div className="crumbbar">
            <p className="crumbbar__path">
              مِلْك <span style={{ color: "var(--faint)" }}>/</span>{" "}
              <strong>{crumb}</strong>
            </p>
            {toolbar}
          </div>
          <div className="page">{children}</div>
          <footer className="footer">
            <span>مِلْك — سوق عقارات محافظة الشرقية</span>
            <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
          </footer>
        </div>
      </div>
    </>
  );
}
