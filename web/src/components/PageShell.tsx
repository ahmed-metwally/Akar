import type { ReactNode } from "react";
import { TopBar } from "./TopBar";

export function PageShell({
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
        <span>مِلْك — سوق عقارات محافظة الشرقية</span>
        <span>التواصلُ داخل المنصة: لا يُعرض رقمُ تليفونٍ على أي صفحة.</span>
      </footer>
    </>
  );
}
