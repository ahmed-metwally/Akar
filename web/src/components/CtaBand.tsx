import { ArrowIcon } from "./icons";

export function CtaBand() {
  return (
    <section className="cta">
      <div className="cta__art" aria-hidden="true">
        <svg width="320" height="96" viewBox="0 0 320 96" fill="none" stroke="currentColor" strokeWidth="1.4">
          <path d="M0 92h320" />
          <path d="M18 92V56h30v36M26 64h14M26 76h14" />
          <path d="M62 92V38l18-12 18 12v54M74 50h28M74 66h28" />
          <path d="M112 92V62h26v30" />
          <path d="M152 92V28l14-16 14 16v64M162 44h20M162 62h20" />
          <path d="M196 92V54h30v38M206 64h14" />
          <path d="M240 92l24-40 24 40z" />
          <path d="M296 92V66h18v26" />
        </svg>
      </div>
      <div className="cta__inner">
        <h2 className="cta__title">مِلْك .. لأن بيتك أهمّ</h2>
        <a className="btn btn--lg" href="/listings">
          ابدأ البحث الآن
          <ArrowIcon />
        </a>
      </div>
    </section>
  );
}
