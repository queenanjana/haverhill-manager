/** A small accessible bar chart: one bar per bucket, an optional target tick, a table for screen readers. */
export interface Bar {
  label: string;
  value: number;
  target?: number;
}

export function BarChart({
  title,
  bars,
  max,
  unit,
  colour,
}: {
  title: string;
  bars: Bar[];
  max?: number;
  unit: string;
  colour: string;
}) {
  const top = Math.max(max ?? 0, ...bars.map((b) => Math.max(b.value, b.target ?? 0)), 1);
  const width = Math.max(bars.length * 28, 140);
  const height = 120;
  const barWidth = width / Math.max(bars.length, 1);
  return (
    <figure className="chart">
      <figcaption>{title}</figcaption>
      <svg viewBox={`0 0 ${width} ${height + 16}`} role="img" aria-label={title} preserveAspectRatio="none">
        <line x1={0} x2={width} y1={height} y2={height} stroke="#d1d5db" />
        {bars.map((b, i) => {
          const h = (b.value / top) * (height - 4);
          return (
            <g key={b.label}>
              <rect x={i * barWidth + 3} y={height - h} width={barWidth - 6} height={h} fill={colour} rx={2}>
                <title>{`${b.label}: ${b.value} ${unit}`}</title>
              </rect>
              {b.target !== undefined && b.target > 0 && (
                <line
                  x1={i * barWidth + 1}
                  x2={(i + 1) * barWidth - 1}
                  y1={height - (b.target / top) * (height - 4)}
                  y2={height - (b.target / top) * (height - 4)}
                  stroke="#111827"
                  strokeDasharray="3 2"
                />
              )}
              <text
                x={i * barWidth + barWidth / 2}
                y={height + 12}
                fontSize={9}
                textAnchor="middle"
                fill="#6b7280"
              >
                {b.label.slice(5)}
              </text>
            </g>
          );
        })}
      </svg>
      <table className="visually-hidden">
        <tbody>
          {bars.map((b) => (
            <tr key={b.label}>
              <th scope="row">{b.label}</th>
              <td>
                {b.value} {unit}
                {b.target !== undefined ? ` (target ${b.target})` : ""}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
