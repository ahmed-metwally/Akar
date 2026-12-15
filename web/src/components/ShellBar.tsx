export function ShellBar({ crumb }: { crumb?: string }) {
  return (
    <header className="shellbar">
      <div style={{ display: "flex", alignItems: "baseline", gap: 8 }}>
        <span className="shellbar__brand">مِلْك</span>
        {crumb ? <span className="shellbar__crumb">· {crumb}</span> : null}
      </div>
      <div className="shellbar__avatar" aria-hidden="true">
        أم
      </div>
    </header>
  );
}
