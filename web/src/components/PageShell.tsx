import type { ReactNode } from "react";
import { TopBar } from "./TopBar";
import { getT } from "@/lib/i18n/server";

export async function PageShell({
  current,
  title,
  lead,
  children,
}: {
  current: string;
  title: string;
  lead?: string;
  children: ReactNode;
}) {
  const { t } = await getT();
  return (
    <>
      <TopBar current={current} />
      <main className="wrap">
        <section className="section">
          <div className="section__head">
            <h1 className="section__title">{title}</h1>
          </div>
          {lead ? <p className="card__body" style={{ fontSize: 15, maxWidth: "70ch" }}>{lead}</p> : null}
          {children}
        </section>
      </main>
      <footer className="footer footer--wide">
        <span>{t("مِلْك — سوق العقارات في مصر")}</span>
        <span>{t("التواصل داخل المنصة: لا يعرض رقم تليفون على أي صفحة.")}</span>
      </footer>
    </>
  );
}
