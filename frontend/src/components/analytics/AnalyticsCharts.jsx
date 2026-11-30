import React, { useState } from 'react';
import { AlertTriangle, Info, ShieldCheck } from 'lucide-react';

export const ProvenanceBanner = ({ datasetId, isSynthetic, provenance, extraNote }) => {
  const isLegacy = datasetId === 'legacy_instacart';
  const isExternalUci = datasetId === 'uci_online_retail_ii';

  const bannerCls = isExternalUci
    ? 'bg-emerald-50/80 border-emerald-200 text-emerald-950'
    : isLegacy
    ? 'bg-amber-50/80 border-amber-200 text-amber-950'
    : 'bg-[#F4F2EA] border-[#D8DDD5] text-[#18201B]';

  const badgeLabel = isExternalUci
    ? 'REAL-WORLD PUBLIC DATASET'
    : isLegacy
    ? 'LEGACY SYNTHETIC DATASET'
    : 'SYNTHETIC DEMONSTRATION DATASET';

  return (
    <div
      className={`rounded-2xl border px-4 py-3 text-xs flex flex-col sm:flex-row sm:items-center justify-between gap-3 ${bannerCls}`}
    >
      <div className="flex items-start gap-2.5">
        {isExternalUci ? (
          <ShieldCheck className="w-4 h-4 text-emerald-700 shrink-0 mt-0.5" />
        ) : isLegacy ? (
          <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
        ) : (
          <Info className="w-4 h-4 text-[#1B4D3E] shrink-0 mt-0.5" />
        )}
        <div>
          <span className="font-bold block">
            {provenance?.dataset_group ||
              (isExternalUci
                ? 'Dataset B — Genuine UCI Online Retail II Public Benchmark (UK Gift/Wholesale, 2009–2011)'
                : isLegacy
                ? 'Dataset A — Legacy Exploratory Supermarket Benchmark (Synthetic Adaptation)'
                : 'Dataset C — BasketIQ Synthetic Indian Supermarket Dataset (n=9,525 valid orders)')}
          </span>
          <span className="text-[11px] text-[#525E57] block mt-0.5">
            {isExternalUci
              ? 'Real UK non-store retail transactions (1,067,371 raw lines -> 39,516 clean invoices, 4,723 SKUs). Original GBP (£) currency & naive UK timestamps preserved; wholesale costs & category taxonomy UNAVAILABLE (Profitability omitted cleanly via BVS renormalization).'
              : isLegacy
              ? 'Relative order sequence only (300 raw / 30 SKUs): lacks calendar timestamps, unit prices, and cost margins; retained strictly for structural parity cross-checks.'
              : 'Aligned to 180 active BasketIQ SKUs with IST timestamps and simulated wholesale margins (INR ₹); metrics reflect deterministic research modeling rather than live commercial store revenue.'}
            {extraNote ? ` ${extraNote}` : ''}
          </span>
        </div>
      </div>
      <span
        className={`shrink-0 px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase tracking-wider border ${
          isExternalUci
            ? 'bg-emerald-700 border-emerald-800 text-white'
            : isLegacy
            ? 'bg-amber-100 border-amber-300 text-amber-900'
            : 'bg-white border-[#D8DDD5] text-[#10271F]'
        }`}
      >
        {badgeLabel}
      </span>
    </div>
  );
};

export const StatCard = ({ label, value, sub, accent = 'default' }) => {
  const badgeColor =
    accent === 'lime'
      ? 'bg-[#10271F] text-[#A3E635]'
      : accent === 'emerald'
      ? 'bg-emerald-50 text-emerald-800'
      : accent === 'amber'
      ? 'bg-amber-50 text-amber-800'
      : 'bg-[#F4F2EA] text-[#18201B]';

  return (
    <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 shadow-2xs flex flex-col justify-between gap-2">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-bold uppercase tracking-wider text-[#525E57]">{label}</span>
      </div>
      <div className="text-2xl font-extrabold text-[#10271F] tracking-tight tabular-nums">{value}</div>
      {sub && (
        <span className={`inline-flex self-start px-2 py-0.5 rounded-md text-[10px] font-semibold ${badgeColor}`}>
          {sub}
        </span>
      )}
    </div>
  );
};

export const GroupedBarChart = ({
  data = [],
  series = [],
  height = 240,
  valueFormatter = (v) => v.toFixed(3),
  yMaxOverride = null,
}) => {
  const [hovered, setHovered] = useState(null);
  if (!data.length || !series.length) {
    return <div className="h-44 flex items-center justify-center text-xs text-[#525E57]">No data available for chart.</div>;
  }

  const allVals = data.flatMap((d) => series.map((s) => Number(d[s.key] ?? 0)));
  const maxVal = yMaxOverride ?? Math.max(0.001, ...allVals) * 1.15;

  const padLeft = 44;
  const padBottom = 52;
  const padTop = 16;
  const padRight = 14;
  const width = Math.max(520, data.length * 76);
  const innerW = width - padLeft - padRight;
  const innerH = height - padTop - padBottom;
  const groupW = innerW / data.length;
  const barGap = 4;
  const barW = Math.max(8, Math.min(28, (groupW - 14 - barGap * (series.length - 1)) / series.length));

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((t) => maxVal * t);

  return (
    <div className="w-full overflow-x-auto">
      <div className="flex flex-wrap items-center gap-4 mb-2 text-[11px] font-semibold text-[#525E57]">
        {series.map((s) => (
          <span key={s.key} className="inline-flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-xs inline-block" style={{ backgroundColor: s.color }} />
            {s.label}
          </span>
        ))}
        {hovered && (
          <span className="ml-auto px-2.5 py-0.5 rounded-full bg-[#10271F] text-[#A3E635] text-[10px] font-bold">
            {hovered.label} — {hovered.seriesLabel}: {valueFormatter(hovered.value)}
          </span>
        )}
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[480px] h-auto" role="img" aria-label="Grouped comparison bar chart">
        {ticks.map((t, i) => {
          const y = padTop + innerH - (t / maxVal) * innerH;
          return (
            <g key={i}>
              <line x1={padLeft} y1={y} x2={width - padRight} y2={y} stroke="#E5E7E3" strokeDasharray="3 3" />
              <text x={padLeft - 6} y={y + 3} textAnchor="end" fontSize="9.5" fill="#525E57">
                {t >= 10 ? t.toFixed(0) : t.toFixed(2)}
              </text>
            </g>
          );
        })}

        {data.map((d, idx) => {
          const cx = padLeft + idx * groupW + groupW / 2;
          const totalBarsW = series.length * barW + (series.length - 1) * barGap;
          const startX = cx - totalBarsW / 2;
          return (
            <g key={d.label + idx}>
              {series.map((s, si) => {
                const val = Number(d[s.key] ?? 0);
                const bh = Math.max(1, (val / maxVal) * innerH);
                const bx = startX + si * (barW + barGap);
                const by = padTop + innerH - bh;
                return (
                  <rect
                    key={s.key}
                    x={bx}
                    y={by}
                    width={barW}
                    height={bh}
                    rx={3}
                    fill={s.color}
                    opacity={hovered && (hovered.idx !== idx || hovered.key !== s.key) ? 0.65 : 1}
                    className="cursor-pointer transition-opacity"
                    onMouseEnter={() => setHovered({ idx, key: s.key, label: d.label, seriesLabel: s.label, value: val })}
                    onMouseLeave={() => setHovered(null)}
                  >
                    <title>{`${d.label} (${s.label}): ${valueFormatter(val)}`}</title>
                  </rect>
                );
              })}
              <text
                x={cx}
                y={padTop + innerH + 14}
                textAnchor="middle"
                fontSize="9.5"
                fontWeight="600"
                fill="#18201B"
              >
                {String(d.shortLabel || d.label).slice(0, 14)}
              </text>
              {d.subLabel && (
                <text x={cx} y={padTop + innerH + 26} textAnchor="middle" fontSize="8.5" fill="#525E57">
                  {d.subLabel}
                </text>
              )}
            </g>
          );
        })}
      </svg>
    </div>
  );
};

export const LineTrendChart = ({
  data = [],
  xKey = 'label',
  series = [],
  height = 220,
  valueFormatter = (v) => String(v),
}) => {
  if (!data.length || !series.length) {
    return <div className="h-44 flex items-center justify-center text-xs text-[#525E57]">No trend data available.</div>;
  }
  const allVals = data.flatMap((d) => series.map((s) => Number(d[s.key] ?? 0)));
  const maxVal = Math.max(0.001, ...allVals) * 1.15;
  const width = 580;
  const padL = 44;
  const padR = 16;
  const padT = 16;
  const padB = 34;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;

  const getX = (i) => padL + (data.length === 1 ? innerW / 2 : (i / (data.length - 1)) * innerW);
  const getY = (v) => padT + innerH - (v / maxVal) * innerH;

  return (
    <div className="w-full overflow-x-auto">
      <div className="flex flex-wrap gap-4 mb-2 text-[11px] font-semibold text-[#525E57]">
        {series.map((s) => (
          <span key={s.key} className="inline-flex items-center gap-1.5">
            <span className="w-3 h-0.5 inline-block" style={{ backgroundColor: s.color }} />
            {s.label}
          </span>
        ))}
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto" role="img" aria-label="Trend line chart">
        {[0, 0.25, 0.5, 0.75, 1].map((t, i) => {
          const val = maxVal * t;
          const y = getY(val);
          return (
            <g key={i}>
              <line x1={padL} y1={y} x2={width - padR} y2={y} stroke="#E5E7E3" strokeDasharray="3 3" />
              <text x={padL - 6} y={y + 3} textAnchor="end" fontSize="9.5" fill="#525E57">
                {val >= 100 ? val.toFixed(0) : val.toFixed(2)}
              </text>
            </g>
          );
        })}

        {series.map((s) => {
          const pts = data.map((d, i) => `${getX(i)},${getY(Number(d[s.key] ?? 0))}`).join(' ');
          return (
            <g key={s.key}>
              <polyline fill="none" stroke={s.color} strokeWidth="2.2" points={pts} />
              {data.map((d, i) => {
                const v = Number(d[s.key] ?? 0);
                return (
                  <circle key={i} cx={getX(i)} cy={getY(v)} r={3.5} fill="#FFFFFF" stroke={s.color} strokeWidth="2">
                    <title>{`${d[xKey]} — ${s.label}: ${valueFormatter(v)}`}</title>
                  </circle>
                );
              })}
            </g>
          );
        })}

        {data.map((d, i) => {
          if (data.length > 14 && i % 2 !== 0 && i !== data.length - 1) return null;
          return (
            <text key={i} x={getX(i)} y={padT + innerH + 16} textAnchor="middle" fontSize="9" fill="#525E57">
              {String(d[xKey]).slice(0, 8)}
            </text>
          );
        })}
      </svg>
    </div>
  );
};

export const ErrorBarCIPlot = ({ rows = [] }) => {
  if (!rows.length) return null;
  const maxVal = Math.max(0.05, ...rows.map((r) => Number(r.ci_high ?? r.mean ?? 0))) * 1.1;
  const width = 620;
  const rowH = 34;
  const height = rows.length * rowH + 34;
  const padL = 178;
  const padR = 24;
  const innerW = width - padL - padR;

  const scaleX = (v) => padL + (v / maxVal) * innerW;

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full min-w-[500px] h-auto" role="img" aria-label="95% Bootstrap Confidence Interval plot">
        {[0, 0.25, 0.5, 0.75, 1].map((t, idx) => {
          const val = maxVal * t;
          const x = scaleX(val);
          return (
            <g key={idx}>
              <line x1={x} y1={10} x2={x} y2={rows.length * rowH + 10} stroke="#E5E7E3" strokeDasharray="3 3" />
              <text x={x} y={rows.length * rowH + 24} textAnchor="middle" fontSize="9.5" fill="#525E57">
                {val.toFixed(3)}
              </text>
            </g>
          );
        })}

        {rows.map((r, i) => {
          const y = 24 + i * rowH;
          const xLow = scaleX(r.ci_low);
          const xHigh = scaleX(r.ci_high);
          const xMean = scaleX(r.mean);
          const isEnhanced = String(r.label).includes('enhanced') || String(r.label).includes('stability');
          const stroke = isEnhanced ? '#1B4D3E' : '#64748B';
          return (
            <g key={r.label}>
              <text x={padL - 8} y={y + 3} textAnchor="end" fontSize="10" fontWeight="600" fill="#18201B">
                {r.label}
              </text>
              <line x1={xLow} y1={y} x2={xHigh} y2={y} stroke={stroke} strokeWidth="2.2" />
              <line x1={xLow} y1={y - 5} x2={xLow} y2={y + 5} stroke={stroke} strokeWidth="2" />
              <line x1={xHigh} y1={y - 5} x2={xHigh} y2={y + 5} stroke={stroke} strokeWidth="2" />
              <circle cx={xMean} cy={y} r={4.5} fill={isEnhanced ? '#A3E635' : '#64748B'} stroke="#10271F" strokeWidth="1.5">
                <title>{`${r.label}: mean=${r.mean.toFixed(4)} [95% CI ${r.ci_low.toFixed(4)} – ${r.ci_high.toFixed(4)}]`}</title>
              </circle>
            </g>
          );
        })}
      </svg>
    </div>
  );
};

export const HeatmapGrid = ({ rows = [], cols = [], getValue, maxVal = 1, cellTitle, colorScheme = 'forest' }) => {
  if (!rows.length || !cols.length) return null;
  const safeMax = Math.max(1, maxVal);
  return (
    <div className="w-full overflow-x-auto">
      <table className="w-full border-collapse text-[10px]">
        <thead>
          <tr>
            <th className="p-1 text-left font-bold text-[#525E57] min-w-[44px]" />
            {cols.map((c) => (
              <th key={c.id} className="p-0.5 text-center font-semibold text-[#525E57]">
                {c.label}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td className="pr-2 py-0.5 font-bold text-[#18201B] whitespace-nowrap">{r.label}</td>
              {cols.map((c) => {
                const v = Number(getValue(r.id, c.id) ?? 0);
                const intensity = Math.min(1, Math.max(0.04, v / safeMax));
                const bg =
                  colorScheme === 'lime'
                    ? `rgba(16, 39, 31, ${0.1 + intensity * 0.85})`
                    : `rgba(27, 77, 62, ${0.06 + intensity * 0.9})`;
                const textCol = intensity > 0.52 ? '#FFFFFF' : '#18201B';
                return (
                  <td
                    key={c.id}
                    title={cellTitle ? cellTitle(r, c, v) : `${r.label} × ${c.label}: ${v}`}
                    className="border border-white/80 text-center font-semibold tabular-nums"
                    style={{ backgroundColor: v === 0 ? '#F4F2EA' : bg, color: v === 0 ? '#9CA3AF' : textCol, height: '24px', minWidth: '22px' }}
                  >
                    {v > 0 && cols.length <= 8 ? v.toFixed(v < 1 ? 2 : 0) : v > 0 ? v : ''}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};

export const ScatterPlot = ({
  points = [],
  xLabel = 'X',
  yLabel = 'Y',
  xFormatter = (v) => v.toFixed(2),
  yFormatter = (v) => v.toFixed(2),
  height = 260,
}) => {
  const [hovered, setHovered] = useState(null);
  if (!points.length) {
    return <div className="h-44 flex items-center justify-center text-xs text-[#525E57]">No scatter points available.</div>;
  }

  const xs = points.map((p) => Number(p.x));
  const ys = points.map((p) => Number(p.y));
  const minX = Math.min(...xs);
  const maxX = Math.max(...xs);
  const minY = Math.min(...ys);
  const maxY = Math.max(...ys);
  const spanX = Math.max(1e-6, maxX - minX);
  const spanY = Math.max(1e-6, maxY - minY);

  const width = 560;
  const padL = 56;
  const padR = 20;
  const padT = 18;
  const padB = 38;
  const innerW = width - padL - padR;
  const innerH = height - padT - padB;

  const px = (x) => padL + ((x - minX) / spanX) * innerW;
  const py = (y) => padT + innerH - ((y - minY) / spanY) * innerH;

  return (
    <div className="w-full overflow-x-auto">
      {hovered && (
        <div className="mb-1.5 px-3 py-1 rounded-lg bg-[#10271F] text-[#FAFAF5] text-[11px] font-medium inline-flex items-center gap-2">
          <span className="font-bold text-[#A3E635]">{hovered.label}</span>
          <span>({xLabel}: {xFormatter(hovered.x)}, {yLabel}: {yFormatter(hovered.y)})</span>
        </div>
      )}
      <svg viewBox={`0 0 ${width} ${height}`} className="w-full h-auto" role="img" aria-label={`${xLabel} vs ${yLabel} scatter plot`}>
        {[0, 0.5, 1].map((t, i) => {
          const yVal = minY + spanY * t;
          const yPos = py(yVal);
          const xVal = minX + spanX * t;
          const xPos = px(xVal);
          return (
            <g key={i}>
              <line x1={padL} y1={yPos} x2={width - padR} y2={yPos} stroke="#E5E7E3" strokeDasharray="3 3" />
              <text x={padL - 6} y={yPos + 3} textAnchor="end" fontSize="9.5" fill="#525E57">
                {yFormatter(yVal)}
              </text>
              <line x1={xPos} y1={padT} x2={xPos} y2={padT + innerH} stroke="#E5E7E3" strokeDasharray="3 3" />
              <text x={xPos} y={padT + innerH + 14} textAnchor="middle" fontSize="9.5" fill="#525E57">
                {xFormatter(xVal)}
              </text>
            </g>
          );
        })}

        <text x={padL + innerW / 2} y={height - 6} textAnchor="middle" fontSize="10" fontWeight="700" fill="#18201B">
          {xLabel}
        </text>
        <text
          x={14}
          y={padT + innerH / 2}
          textAnchor="middle"
          fontSize="10"
          fontWeight="700"
          fill="#18201B"
          transform={`rotate(-90 14 ${padT + innerH / 2})`}
        >
          {yLabel}
        </text>

        {points.map((p, idx) => (
          <circle
            key={idx}
            cx={px(p.x)}
            cy={py(p.y)}
            r={p.highlight ? 6.5 : 4.5}
            fill={p.color || '#1B4D3E'}
            stroke={p.highlight ? '#10271F' : '#FFFFFF'}
            strokeWidth={p.highlight ? 2 : 1}
            opacity={0.86}
            className="cursor-pointer"
            onMouseEnter={() => setHovered(p)}
            onMouseLeave={() => setHovered(null)}
          >
            <title>{`${p.label}: ${xLabel}=${xFormatter(p.x)}, ${yLabel}=${yFormatter(p.y)}`}</title>
          </circle>
        ))}
      </svg>
    </div>
  );
};

export const RadarPolygon = ({ axes = [], size = 230 }) => {
  if (!axes.length) return null;
  const cx = size / 2;
  const cy = size / 2;
  const rMax = size * 0.34;
  const angleStep = (2 * Math.PI) / axes.length;

  const pt = (i, normVal) => {
    const angle = -Math.PI / 2 + i * angleStep;
    const r = Math.max(0.03, Math.min(1, normVal)) * rMax;
    return [cx + r * Math.cos(angle), cy + r * Math.sin(angle)];
  };

  const polyPoints = axes.map((a, i) => pt(i, a.value).join(',')).join(' ');

  return (
    <svg viewBox={`0 0 ${size} ${size}`} className="w-full max-w-[230px] mx-auto h-auto" role="img" aria-label="BVS 6-component radar profile">
      {[0.25, 0.5, 0.75, 1].map((ring) => (
        <polygon
          key={ring}
          fill="none"
          stroke="#E5E7E3"
          points={axes.map((_, i) => pt(i, ring).join(',')).join(' ')}
        />
      ))}
      {axes.map((a, i) => {
        const [ox, oy] = pt(i, 1);
        const [lx, ly] = pt(i, 1.24);
        return (
          <g key={a.label}>
            <line x1={cx} y1={cy} x2={ox} y2={oy} stroke="#D8DDD5" />
            <text x={lx} y={ly + 3} textAnchor="middle" fontSize="9.5" fontWeight="700" fill="#18201B">
              {a.label}
            </text>
          </g>
        );
      })}
      <polygon fill="rgba(163, 230, 53, 0.35)" stroke="#10271F" strokeWidth="2" points={polyPoints} />
      {axes.map((a, i) => {
        const [px, py] = pt(i, a.value);
        return (
          <circle key={a.label} cx={px} cy={py} r={3.5} fill="#10271F">
            <title>{`${a.label}: ${Number(a.value).toFixed(3)}`}</title>
          </circle>
        );
      })}
    </svg>
  );
};

export const ContributionWaterfall = ({ items = [] }) => {
  if (!items.length) return null;
  const maxContrib = Math.max(0.05, ...items.map((x) => Number(x.weighted ?? 0)));
  return (
    <div className="space-y-2">
      {items.map((c) => {
        const pct = Math.min(100, (Number(c.weighted ?? 0) / maxContrib) * 100);
        return (
          <div key={c.label} className="space-y-1">
            <div className="flex items-center justify-between text-[11px]">
              <span className="font-bold text-[#18201B]">{c.label}</span>
              <span className="tabular-nums text-[#525E57]">
                raw {Number(c.raw ?? 0).toFixed(3)} × w {Number(c.weight ?? 0).toFixed(2)} ={' '}
                <strong className="text-[#10271F]">+{Number(c.weighted ?? 0).toFixed(4)}</strong>
              </span>
            </div>
            <div className="h-2.5 bg-[#F4F2EA] rounded-full overflow-hidden">
              <div className="h-full rounded-full transition-all" style={{ width: `${pct}%`, backgroundColor: c.color || '#1B4D3E' }} />
            </div>
          </div>
        );
      })}
    </div>
  );
};
