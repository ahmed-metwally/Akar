import type { ReactNode } from "react";
import { Sidebar } from "./Sidebar";
import { SiteFooter } from "./SiteFooter";
import { TopBar } from "./TopBar";
import { getT } from "@/lib/i18n/server";

export async function AppShell({
  current,
  crumb,
  toolbar,
  children,
}: {
  current: string;
  crumb: string;
  toolbar?: ReactNode;
  children: ReactNode;
}) {
  const { t } = await getT();
  return (
    <>
      <TopBar current={current} />
      <div className="shell">
        <Sidebar current={current} />
        <div className="main">
          <div className="crumbbar">
            <p className="crumbbar__path">
              {t("مِلْك")} <span style={{ color: "var(--faint)" }}>/</span>{" "}
              <strong>{crumb}</strong>
            </p>
            {toolbar}
          </div>
          <div className="page">{children}</div>
        </div>
      </div>

      {/*
        الذيلُ خارج `.shell` لا داخل عمود المحتوى: يمتدّ تحت الصفحة كلِّها
        بما فيها القائمة الجانبية، وإلا بقي بجانبه فراغٌ بعرض القائمة.
      */}
      <SiteFooter />
    </>
  );
}
