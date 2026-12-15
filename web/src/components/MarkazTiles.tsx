/** تصفُّحٌ بالمركز: سطحُ تنقّلٍ يصحّ قبل أن يُنشر إعلانٌ واحد (MELK-0013). */
export function MarkazTiles({
  markazOptions,
  purpose,
}: {
  markazOptions: readonly string[];
  purpose: string;
}) {
  return (
    <div className="tiles">
      {markazOptions.map((markaz) => (
        <a
          key={markaz}
          className="tile"
          href={`/listings?purpose=${purpose}&markaz=${encodeURIComponent(markaz)}`}
        >
          <span className="tile__name">{markaz}</span>
          <span className="tile__go" aria-hidden="true">‹</span>
        </a>
      ))}
    </div>
  );
}
