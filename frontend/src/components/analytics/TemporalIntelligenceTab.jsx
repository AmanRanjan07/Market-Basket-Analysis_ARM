import React, { useEffect, useState } from 'react';
import { Clock, Download } from 'lucide-react';
import { apiClient } from '../../api/client';
import { GroupedBarChart, HeatmapGrid, LineTrendChart, ProvenanceBanner } from './AnalyticsCharts';

const DOW_LABELS = [
  { id: 0, label: 'Mon' },
  { id: 1, label: 'Tue' },
  { id: 2, label: 'Wed' },
  { id: 3, label: 'Thu' },
  { id: 4, label: 'Fri' },
  { id: 5, label: 'Sat' },
  { id: 6, label: 'Sun' },
];
const HOURS = Array.from({ length: 24 }, (_, h) => ({ id: h, label: String(h).padStart(2, '0') }));

export const TemporalIntelligenceTab = ({ datasetId, onExport }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient
      .get('/admin/analytics/temporal', { params: { datasetId } })
      .then((res) => active && setData(res.data))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) return <div className="py-12 text-center text-xs text-[#525E57]">Loading temporal purchase intelligence...</div>;
  if (!data || data.available === false) {
    return <div className="p-6 rounded-2xl border border-amber-200 bg-amber-50 text-xs">{data?.message || 'Temporal data unavailable.'}</div>;
  }

  const prof = data.profiles || {};
  const heatMapLookup = {};
  let heatMax = 1;
  (data.heatmap7x24 || []).forEach((cell) => {
    heatMapLookup[`${cell.dow}_${cell.hour}`] = cell.count;
    if (cell.count > heatMax) heatMax = cell.count;
  });

  const periodBars = (prof.by_shopping_period || []).map((p) => ({
    label: p.period,
    shortLabel: p.period.replace('_', ' '),
    orders: p.transaction_count,
  }));

  const monthLines = (prof.by_month || []).map((m) => ({
    label: m.year_month,
    orders: m.transaction_count,
    aov: m.avg_order_value,
  }));

  return (
    <div className="space-y-6">
      <ProvenanceBanner datasetId={data.datasetId} isSynthetic={Boolean(data.isSynthetic)} extraNote={`Timezone Policy: ${data.timezonePolicy}.`} />

      {/* 7x24 Heatmap */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-extrabold text-[#10271F] flex items-center gap-2">
              <Clock className="w-4 h-4 text-[#1B4D3E]" /> Day-of-Week × Hour-of-Day Order Density Heatmap
            </h2>
            <p className="text-[11px] text-[#525E57]">
              Strict training-split orders only ({prof.seasonal_assumption_note || data.timezonePolicy}).
            </p>
          </div>
          <button
            type="button"
            onClick={() => onExport('temporal_csv')}
            className="px-3 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] hover:bg-[#F4F2EA] text-[11px] font-bold text-[#10271F] inline-flex items-center gap-1"
          >
            <Download className="w-3.5 h-3.5" /> Export Temporal CSV
          </button>
        </div>

        <HeatmapGrid
          rows={DOW_LABELS}
          cols={HOURS}
          maxVal={heatMax}
          getValue={(d, h) => heatMapLookup[`${d}_${h}`] ?? 0}
          cellTitle={(r, c, v) => `${r.label} ${c.label}:00 — ${v} training orders`}
        />
      </div>

      {/* Shopping Periods + Monthly Trend */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-[#10271F]">Shopping Period Distribution</h3>
          <GroupedBarChart
            data={periodBars}
            series={[{ key: 'orders', label: 'Training Orders', color: '#10271F' }]}
            valueFormatter={(v) => `${Math.round(v)} orders`}
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-[#10271F]">
            {data.hasCalendarDates ? 'Monthly Transaction Volume Trend' : 'Hourly Order Distribution'}
          </h3>
          {data.hasCalendarDates && monthLines.length > 0 ? (
            <LineTrendChart
              data={monthLines}
              series={[
                { key: 'orders', label: 'Orders', color: '#10271F' },
                { key: 'aov', label: 'Avg Order Value (₹)', color: '#B45309' },
              ]}
              valueFormatter={(v) => Number(v).toFixed(0)}
            />
          ) : (
            <LineTrendChart
              data={(prof.by_hour_of_day || []).map((h) => ({ label: `${h.hour_of_day}h`, orders: h.transaction_count }))}
              series={[{ key: 'orders', label: 'Orders', color: '#1B4D3E' }]}
              valueFormatter={(v) => `${Math.round(v)}`}
            />
          )}
        </div>
      </div>

      {/* Context-Specific Rules vs Global */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] overflow-hidden">
        <div className="px-4 py-3 bg-[#FAFAF5] border-b border-[#E5E7E3] text-xs font-extrabold text-[#10271F]">
          Highest Context-Specific Rule Lift Shifts (Time-Period Conditioning)
        </div>
        <div className="overflow-x-auto max-h-80">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#F4F2EA] text-[10px] font-extrabold uppercase text-[#525E57]">
                <th className="p-3">Context</th>
                <th className="p-3">Rule</th>
                <th className="p-3 text-right">Context Conf</th>
                <th className="p-3 text-right">Context Lift</th>
                <th className="p-3 text-right">Global Lift</th>
                <th className="p-3 text-right">Lift Δ</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7E3]">
              {(data.topTemporalRules || []).slice(0, 15).map((r, i) => (
                <tr key={i} className="hover:bg-[#FAFAF5]">
                  <td className="p-3 font-bold text-[#10271F]">{r.context_key}</td>
                  <td className="p-3">
                    {(r.antecedent_names || []).join(' + ')} →{' '}
                    <span className="font-semibold text-[#1B4D3E]">{(r.consequent_names || []).join(' + ')}</span>
                  </td>
                  <td className="p-3 text-right tabular-nums">{(Number(r.context_confidence ?? 0) * 100).toFixed(1)}%</td>
                  <td className="p-3 text-right tabular-nums font-extrabold text-[#10271F]">{Number(r.context_lift ?? 0).toFixed(2)}×</td>
                  <td className="p-3 text-right tabular-nums text-[#525E57]">{Number(r.global_lift ?? 0).toFixed(2)}×</td>
                  <td className="p-3 text-right tabular-nums font-bold text-emerald-700">
                    +{Number(r.lift_delta_vs_global ?? 0).toFixed(2)}×
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
