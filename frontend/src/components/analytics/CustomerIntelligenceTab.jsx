import React, { useEffect, useState } from 'react';
import { Users, Download, AlertTriangle } from 'lucide-react';
import { apiClient } from '../../api/client';
import { GroupedBarChart, LineTrendChart, ProvenanceBanner, ScatterPlot, StatCard } from './AnalyticsCharts';

const CLUSTER_COLORS = ['#10271F', '#A3E635', '#0369A1', '#B45309', '#7C3AED'];

export const CustomerIntelligenceTab = ({ datasetId, onExport }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient
      .get('/admin/analytics/customers', { params: { datasetId } })
      .then((res) => active && setData(res.data))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) return <div className="py-12 text-center text-xs text-[#525E57]">Loading RFM segments &amp; clustering diagnostics...</div>;
  if (!data || data.available === false) {
    return <div className="p-6 rounded-2xl border border-amber-200 bg-amber-50 text-xs">{data?.message || 'Customer analytics unavailable.'}</div>;
  }

  const evalDoc = data.clusteringEvaluation || {};
  const evalRows = evalDoc.evaluations || [];
  const segs = data.rfmSegments || [];
  const scatterPts = (data.scatterProjection?.points || []).map((p) => ({
    x: p.x,
    y: p.y,
    label: `Cluster ${p.clusterId} · ${p.segment}`,
    color: CLUSTER_COLORS[p.clusterId % CLUSTER_COLORS.length],
  }));

  return (
    <div className="space-y-6">
      <ProvenanceBanner datasetId={data.datasetId} isSynthetic={Boolean(data.isSynthetic)} />

      {/* Explicit Modest Clustering Quality & Feature Limitation Disclosure */}
      <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-950 flex items-start justify-between gap-3 flex-wrap">
        <div className="flex items-start gap-2.5 max-w-4xl">
          <AlertTriangle className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
          <div className="space-y-1">
            <span className="font-extrabold block">Methodological Honesty Note (Clustering &amp; RFM Capability: {data.rfmCapability})</span>
            <p className="text-[11px] text-amber-900">
              {evalDoc.quality_caveat ||
                'Silhouette < 0.40 indicates moderate overlapping retail customer segments rather than sharply disjoint groups; retain interpretable RFM alongside K-Means.'}
              {(data.missingFeatureLimitations || []).length > 0 && ` Limitations: ${(data.missingFeatureLimitations || []).join('; ')}`}
            </p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => onExport('customer_segments_csv')}
          className="px-3 py-1.5 rounded-lg bg-white border border-amber-300 font-bold text-[11px] text-[#10271F] inline-flex items-center gap-1"
        >
          <Download className="w-3.5 h-3.5" /> Export Segments CSV
        </button>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard label="Training Customers Profiled" value={Number(data.trainingCustomers ?? 0).toLocaleString()} sub={`RFM Capability: ${data.rfmCapability}`} />
        <StatCard label="Rule-Based RFM Segments" value={segs.length} sub="Strict training-split boundaries" />
        <StatCard
          label="Selected K-Means K"
          value={`K = ${evalDoc.selected_k ?? 2}`}
          sub={`Silhouette ${Number(evalDoc.selection_metrics?.silhouette_score ?? 0).toFixed(4)}`}
          accent="amber"
        />
        <StatCard
          label="Davies-Bouldin / ARI Stability"
          value={Number(evalDoc.selection_metrics?.davies_bouldin_index ?? 0).toFixed(3)}
          sub={`Seed ARI: ${Number(evalDoc.selection_metrics?.seed_stability_mean_ari ?? 0).toFixed(2)}`}
        />
      </div>

      {/* RFM Segments Distribution + Cluster Diagnostics */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-[#10271F]">RFM Segment Distribution</h3>
          <GroupedBarChart
            data={segs.map((s) => ({
              label: s.segment_name,
              shortLabel: String(s.segment_name).slice(0, 12),
              customers: s.customer_count,
            }))}
            series={[{ key: 'customers', label: 'Customers', color: '#10271F' }]}
            valueFormatter={(v) => `${Math.round(v)}`}
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-[#10271F]">K-Means Cluster Validation (k = 2..8)</h3>
          <LineTrendChart
            data={evalRows.map((r) => ({
              label: `k=${r.k}`,
              silhouette: r.silhouette_score,
              ari: r.seed_stability_mean_ari,
            }))}
            series={[
              { key: 'silhouette', label: 'Silhouette Score', color: '#10271F' },
              { key: 'ari', label: 'Seed Stability ARI', color: '#15803D' },
            ]}
            valueFormatter={(v) => Number(v).toFixed(3)}
          />
        </div>
      </div>

      {/* Real 2D Scatter & Histograms */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-extrabold text-[#10271F]">Customer Space Projection ({scatterPts.length} sampled profiles)</h3>
              <p className="text-[11px] text-[#525E57]">Coloured by K-Means Cluster Assignment — zero PII or personal names included.</p>
            </div>
            <div className="flex gap-2 text-[11px] font-bold">
              {(data.clusters || []).map((c) => (
                <span key={c.cluster_id} className="inline-flex items-center gap-1">
                  <span className="w-2.5 h-2.5 rounded-full inline-block" style={{ backgroundColor: CLUSTER_COLORS[c.cluster_id % CLUSTER_COLORS.length] }} />
                  Cluster {c.cluster_id} ({c.customer_count})
                </span>
              ))}
            </div>
          </div>
          <ScatterPlot
            points={scatterPts}
            xLabel={data.scatterProjection?.xAxisLabel || 'Order Frequency'}
            yLabel={data.scatterProjection?.yAxisLabel || 'Monetary / Items'}
            xFormatter={(v) => v.toFixed(1)}
            yFormatter={(v) => v.toFixed(0)}
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
          <h3 className="text-sm font-extrabold text-[#10271F]">Frequency Distribution</h3>
          <GroupedBarChart
            data={(data.histograms?.frequency || []).map((h) => ({ label: h.range, count: h.count }))}
            series={[{ key: 'count', label: 'Customers', color: '#1B4D3E' }]}
            height={170}
            valueFormatter={(v) => `${Math.round(v)}`}
          />
          {data.histograms?.recency?.length > 0 && (
            <>
              <h3 className="text-sm font-extrabold text-[#10271F] pt-2">Recency (Days) Distribution</h3>
              <GroupedBarChart
                data={data.histograms.recency.map((h) => ({ label: h.range, count: h.count }))}
                series={[{ key: 'count', label: 'Customers', color: '#B45309' }]}
                height={150}
                valueFormatter={(v) => `${Math.round(v)}`}
              />
            </>
          )}
        </div>
      </div>

      {/* Segment Metrics & Top Products */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] overflow-hidden">
        <div className="px-4 py-3 bg-[#FAFAF5] border-b border-[#E5E7E3] text-xs font-extrabold text-[#10271F]">
          RFM Segment Summary &amp; Top Segment SKU Affinities
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-[#F4F2EA] text-[10px] font-extrabold uppercase text-[#525E57]">
                <th className="p-3">Segment</th>
                <th className="p-3 text-right">Customers</th>
                <th className="p-3 text-right">Share</th>
                <th className="p-3 text-right">Mean Recency</th>
                <th className="p-3 text-right">Mean Freq</th>
                <th className="p-3 text-right">Mean Spend</th>
                <th className="p-3">Highest Penetration SKUs</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E5E7E3]">
              {segs.map((s) => {
                const topSkus = (data.segmentTopProducts?.[s.segment_name] || []).slice(0, 3);
                return (
                  <tr key={s.segment_name} className="hover:bg-[#FAFAF5]">
                    <td className="p-3 font-extrabold text-[#10271F]">{s.segment_name}</td>
                    <td className="p-3 text-right tabular-nums">{s.customer_count}</td>
                    <td className="p-3 text-right tabular-nums">{((s.customer_share ?? 0) * 100).toFixed(1)}%</td>
                    <td className="p-3 text-right tabular-nums">
                      {s.mean_recency_days != null ? `${Number(s.mean_recency_days).toFixed(1)} d` : 'N/A'}
                    </td>
                    <td className="p-3 text-right tabular-nums">{Number(s.mean_frequency ?? 0).toFixed(2)}</td>
                    <td className="p-3 text-right tabular-nums">
                      {s.mean_monetary != null
                        ? `${data.currency === 'GBP' ? '£' : '₹'}${Number(s.mean_monetary).toFixed(0)}`
                        : 'N/A'}
                    </td>
                    <td className="p-3 text-[11px] text-[#525E57]">
                      {topSkus.map((t) => `${String(t.productName).split('—')[0].trim()} (${(t.penetration * 100).toFixed(0)}%)`).join(', ') || '—'}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
