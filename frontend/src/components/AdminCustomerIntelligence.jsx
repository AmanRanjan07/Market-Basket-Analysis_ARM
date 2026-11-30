import React, { useState, useEffect, useCallback } from 'react';
import { Users, Layers, Clock, UserCheck, AlertCircle, BarChart3 } from 'lucide-react';
import { apiClient } from '../api/client';
import { formatINR } from '../utils/currency';

const PERIOD_LABELS = {
  EARLY_MORNING: 'Early Morning (00–05h)',
  MORNING: 'Morning (06–11h)',
  AFTERNOON: 'Afternoon (12–16h)',
  EVENING: 'Evening (17–20h)',
  NIGHT: 'Night (21–23h)',
};

const DOW_LABELS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

export const AdminCustomerIntelligence = () => {
  const [datasetId, setDatasetId] = useState('basketiq_synthetic');
  const [subTab, setSubTab] = useState('overview');
  const [contextType, setContextType] = useState('period');
  const [overview, setOverview] = useState(null);
  const [temporal, setTemporal] = useState(null);
  const [available, setAvailable] = useState(true);
  const [loading, setLoading] = useState(true);

  const loadIntelligence = useCallback(async () => {
    setLoading(true);
    try {
      const [ovRes, tmpRes] = await Promise.all([
        apiClient.get(`/admin/intelligence/overview?datasetId=${datasetId}`),
        apiClient.get(`/admin/intelligence/temporal?datasetId=${datasetId}&contextType=${contextType}&limit=12`),
      ]);
      const ov = ovRes.data?.data;
      const tp = tmpRes.data?.data;
      if (ov?.available) {
        setOverview(ov);
        setTemporal(tp?.available ? tp : null);
        setAvailable(true);
      } else {
        setOverview(null);
        setTemporal(null);
        setAvailable(false);
      }
    } catch {
      setAvailable(false);
      setOverview(null);
      setTemporal(null);
    } finally {
      setLoading(false);
    }
  }, [datasetId, contextType]);

  useEffect(() => {
    loadIntelligence();
  }, [loadIntelligence]);

  const meta = overview?.metadata;
  const segments = overview?.segments;
  const clusters = overview?.clusters;
  const tSummary = temporal?.summary;
  const tProducts = temporal?.products;

  return (
    <div className="space-y-5">
      {/* Header & Dataset Selector */}
      <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-brand-900 text-limeaccent flex items-center justify-center">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-base font-black text-charcoal">Customer &amp; Temporal Intelligence (Phase 5)</h2>
                {meta && (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                    {meta.is_synthetic ? 'Synthetic Training Dataset' : 'Non-Synthetic Dataset'} · {meta.rfm_capability}
                  </span>
                )}
              </div>
              <p className="text-xs text-gray-600">
                Computed strictly on training split customers ({meta?.total_training_customers ?? '—'} customers / {meta?.total_training_transactions ?? '—'} orders; {meta?.test_transactions_excluded ?? '—'} test orders excluded)
              </p>
            </div>
          </div>

          <select
            aria-label="Intelligence Dataset"
            value={datasetId}
            onChange={(e) => setDatasetId(e.target.value)}
            className="px-3 py-2 rounded-xl border border-gray-200 text-xs font-bold text-charcoal bg-white"
          >
            <option value="basketiq_synthetic">BasketIQ Synthetic (Full RFM · 954 Train Customers)</option>
            <option value="legacy_instacart">Legacy Instacart (Partial RF · 75 Train Customers)</option>
          </select>
        </div>

        {/* Sub-tabs */}
        <div className="flex flex-wrap gap-2 border-t border-gray-100 pt-3">
          {[
            { id: 'overview', label: 'Overview & RFM', icon: BarChart3 },
            { id: 'clusters', label: 'RFM vs K-Means', icon: Layers },
            { id: 'temporal', label: 'Temporal Patterns', icon: Clock },
            { id: 'archetypes', label: 'Demo Profiles (Isolated)', icon: UserCheck },
          ].map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                type="button"
                onClick={() => setSubTab(tab.id)}
                className={`px-3.5 py-2 rounded-xl text-xs font-extrabold flex items-center gap-1.5 transition-colors ${
                  subTab === tab.id
                    ? 'bg-brand-900 text-white'
                    : 'bg-ivory text-gray-600 hover:bg-gray-100 border border-gray-200'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {tab.label}
              </button>
            );
          })}
        </div>
      </div>

      {loading ? (
        <div className="bg-white rounded-2xl border border-gray-200 p-10 text-center text-xs text-gray-500">
          Loading Phase 5 customer and temporal intelligence artifacts...
        </div>
      ) : !available ? (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 flex items-center gap-3 text-xs text-amber-900">
          <AlertCircle className="w-5 h-5 shrink-0 text-amber-700" />
          <div>
            <p className="font-bold">Customer Intelligence Artifacts Unavailable</p>
            <p className="text-amber-800 mt-0.5">
              Start FastAPI (`ai-service`) after running `scripts/run_phase5_intelligence.py` to inspect customer profiles, RFM segments, K-Means clusters, and temporal analytics.
            </p>
          </div>
        </div>
      ) : (
        <>
          {/* 1. Overview & RFM Tab */}
          {subTab === 'overview' && meta && segments && (
            <div className="space-y-5">
              <div className="grid grid-cols-2 lg:grid-cols-5 gap-3">
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Training Customers</span>
                  <span className="text-xl font-black text-charcoal">{meta.total_training_customers}</span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Mean Orders / Customer</span>
                  <span className="text-xl font-black text-charcoal">
                    {meta.profile_summary?.avg_purchase_frequency?.toFixed(2) ?? '—'}
                  </span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Avg Basket Size</span>
                  <span className="text-xl font-black text-charcoal">
                    {meta.profile_summary?.avg_basket_size?.toFixed(2) ?? '—'} items
                  </span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Avg Order Value</span>
                  <span className="text-xl font-black text-brand-700">
                    {meta.profile_summary?.avg_order_value != null
                      ? formatINR(meta.profile_summary.avg_order_value)
                      : 'Unavailable'}
                  </span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Repeat-Item Ratio</span>
                  <span className="text-xl font-black text-charcoal">
                    {meta.profile_summary?.avg_repeat_purchase_ratio != null
                      ? `${(meta.profile_summary.avg_repeat_purchase_ratio * 100).toFixed(1)}%`
                      : '—'}
                  </span>
                </div>
              </div>

              {/* RFM Distributions (where available) */}
              <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-4">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <h3 className="text-sm font-black text-charcoal">RFM Segment Distribution ({segments.eligible_customers} Customers)</h3>
                  <span className="text-xs text-gray-500">
                    Mode: {segments.rfm_capability === 'FULL_RFM' ? 'Full RFM (Recency + Frequency + Monetary)' : 'Partial RF (Monetary & Calendar Dates Unavailable)'}
                  </span>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-ivory border-b border-gray-200 text-gray-600 font-extrabold uppercase">
                        <th className="p-3">Segment</th>
                        <th className="p-3 text-right">Customers</th>
                        <th className="p-3 text-right">Share</th>
                        <th className="p-3">Distribution</th>
                        <th className="p-3 text-right">Mean Recency (d)</th>
                        <th className="p-3 text-right">Mean Freq</th>
                        <th className="p-3 text-right">Mean Spend</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {(segments.segment_summary || []).map((seg) => (
                        <tr key={seg.segment_name} className="hover:bg-gray-50/70">
                          <td className="p-3 font-bold text-charcoal">{seg.segment_name}</td>
                          <td className="p-3 text-right font-mono font-bold">{seg.customer_count}</td>
                          <td className="p-3 text-right font-mono">{(seg.customer_share * 100).toFixed(1)}%</td>
                          <td className="p-3 w-40">
                            <div className="w-full bg-gray-100 rounded-full h-2 overflow-hidden">
                              <div
                                className="bg-brand-900 h-2 rounded-full"
                                style={{ width: `${Math.min(100, seg.customer_share * 100)}%` }}
                              />
                            </div>
                          </td>
                          <td className="p-3 text-right font-mono text-gray-700">
                            {seg.mean_recency_days != null ? seg.mean_recency_days.toFixed(1) : 'N/A'}
                          </td>
                          <td className="p-3 text-right font-mono text-gray-700">{seg.mean_frequency.toFixed(2)}</td>
                          <td className="p-3 text-right font-mono font-bold text-brand-700">
                            {seg.mean_monetary != null ? formatINR(seg.mean_monetary) : 'N/A'}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* 2. RFM vs K-Means Tab */}
          {subTab === 'clusters' && clusters && (
            <div className="space-y-5">
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Selected Clusters (K)</span>
                  <span className="text-xl font-black text-charcoal">{clusters.selected_k}</span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Silhouette Score</span>
                  <span className="text-xl font-black text-brand-700">
                    {clusters.selection_metrics?.silhouette_score?.toFixed(4) ?? '—'}
                  </span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">Davies-Bouldin / CH</span>
                  <span className="text-sm font-black text-charcoal">
                    {clusters.selection_metrics?.davies_bouldin_index?.toFixed(3)} / {clusters.selection_metrics?.calinski_harabasz_score?.toFixed(1)}
                  </span>
                </div>
                <div className="bg-white p-4 rounded-2xl border border-gray-200">
                  <span className="text-[11px] font-bold text-gray-500 uppercase block">RFM vs K-Means ARI</span>
                  <span className="text-xl font-black text-charcoal">
                    {clusters.rfm_vs_kmeans_comparison?.adjusted_rand_index?.toFixed(4) ?? 'N/A'}
                  </span>
                </div>
              </div>

              {clusters.quality_caveat && (
                <div className="bg-ivory border border-gray-200 rounded-xl px-4 py-3 text-xs text-gray-700">
                  <strong>Clustering Note:</strong> {clusters.quality_caveat}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {(clusters.cluster_profiles || []).map((cp) => (
                  <div key={cp.cluster_id} className="bg-white rounded-2xl border border-gray-200 p-5 space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div>
                        <span className="text-[11px] font-extrabold text-brand-700 uppercase">Cluster {cp.cluster_id}</span>
                        <h4 className="text-sm font-black text-charcoal">{cp.cluster_label}</h4>
                      </div>
                      <span className="px-2.5 py-1 rounded-full bg-brand-900 text-limeaccent text-xs font-extrabold">
                        {cp.customer_count} ({(cp.customer_share * 100).toFixed(1)}%)
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 text-xs bg-ivory p-3 rounded-xl">
                      <div>
                        <span className="text-gray-500 block">Mean Freq</span>
                        <strong className="text-charcoal">{cp.mean_frequency.toFixed(2)} orders</strong>
                      </div>
                      <div>
                        <span className="text-gray-500 block">Mean Spend</span>
                        <strong className="text-charcoal">{cp.mean_monetary != null ? formatINR(cp.mean_monetary) : 'N/A'}</strong>
                      </div>
                      <div>
                        <span className="text-gray-500 block">Repeat Ratio</span>
                        <strong className="text-charcoal">{(cp.mean_repeat_purchase_ratio * 100).toFixed(1)}%</strong>
                      </div>
                    </div>
                    <div className="text-xs text-gray-600">
                      <strong>Top Categories:</strong>{' '}
                      {(cp.preferred_categories || []).map((c) => c.category_name).join(', ') || 'None'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 3. Temporal Patterns Tab */}
          {subTab === 'temporal' && tSummary && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-3">
                  <h3 className="text-sm font-black text-charcoal">
                    Transactions by Shopping Period ({tSummary.timezone_policy})
                  </h3>
                  <div className="space-y-2.5 text-xs">
                    {(tSummary.by_shopping_period || []).map((row) => (
                      <div key={row.period} className="space-y-1">
                        <div className="flex justify-between font-semibold text-charcoal">
                          <span>{PERIOD_LABELS[row.period] || row.period}</span>
                          <span className="font-mono">{row.transaction_count} ({(row.share * 100).toFixed(1)}%)</span>
                        </div>
                        <div className="w-full bg-gray-100 rounded-full h-2">
                          <div className="bg-brand-900 h-2 rounded-full" style={{ width: `${row.share * 100}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-3">
                  <h3 className="text-sm font-black text-charcoal">Transactions by Day of Week</h3>
                  <div className="space-y-2 text-xs">
                    {(tSummary.by_day_of_week || []).map((row) => (
                      <div key={row.day_of_week} className="space-y-1">
                        <div className="flex justify-between font-semibold text-charcoal">
                          <span>{DOW_LABELS[row.day_of_week] ?? `Day ${row.day_of_week}`}</span>
                          <span className="font-mono">{row.transaction_count} ({(row.share * 100).toFixed(1)}%)</span>
                        </div>
                        <div className="w-full bg-gray-100 rounded-full h-2">
                          <div className="bg-emerald-600 h-2 rounded-full" style={{ width: `${Math.min(100, row.share * 250)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>

              <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-3">
                <div className="flex items-center justify-between flex-wrap gap-2">
                  <h3 className="text-sm font-black text-charcoal">Top Temporal Product Affinity Ratios</h3>
                  <select
                    aria-label="Temporal Context Axis"
                    value={contextType}
                    onChange={(e) => setContextType(e.target.value)}
                    className="px-2.5 py-1.5 rounded-lg border border-gray-200 text-xs font-bold"
                  >
                    <option value="period">By Shopping Period</option>
                    <option value="day_of_week">By Day of Week</option>
                    {tSummary.has_calendar_dates && <option value="weekend">Weekday vs Weekend</option>}
                    {tSummary.has_calendar_dates && <option value="season">By Meteorological Season</option>}
                  </select>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="bg-ivory border-b border-gray-200 text-gray-600 font-extrabold uppercase">
                        <th className="p-2.5">Context</th>
                        <th className="p-2.5">Product</th>
                        <th className="p-2.5 text-right">Ctx Hits / N</th>
                        <th className="p-2.5 text-right">Ctx Prob</th>
                        <th className="p-2.5 text-right">Global Prob</th>
                        <th className="p-2.5 text-right">Affinity Ratio</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {(tProducts?.product_affinities || []).map((row, idx) => (
                        <tr key={`${row.context_value}-${row.canonical_product_id}-${idx}`}>
                          <td className="p-2.5 font-bold text-charcoal">{row.context_value}</td>
                          <td className="p-2.5 text-gray-800">{row.product_name}</td>
                          <td className="p-2.5 text-right font-mono">{row.product_context_count} / {row.context_transaction_count}</td>
                          <td className="p-2.5 text-right font-mono">{(row.context_probability * 100).toFixed(2)}%</td>
                          <td className="p-2.5 text-right font-mono">{(row.global_probability * 100).toFixed(2)}%</td>
                          <td className="p-2.5 text-right font-mono font-extrabold text-brand-700">
                            {row.temporal_affinity_ratio?.toFixed(2)}x
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <p className="text-[11px] text-gray-500">{tSummary.seasonal_assumption_note}</p>
              </div>
            </div>
          )}

          {/* 4. Demo Archetypes Tab */}
          {subTab === 'archetypes' && segments && (
            <div className="space-y-4">
              <div className="bg-amber-50 border border-amber-200 rounded-xl p-3.5 text-xs text-amber-900">
                <strong>Isolated Presentation Profiles:</strong> Selected directly from computed synthetic profiles for academic demonstration only. Never linked to authenticated customer accounts.
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {(segments.demo_archetypes || []).map((arch) => (
                  <div key={arch.canonical_customer_id} className="bg-white rounded-2xl border border-gray-200 p-5 space-y-2.5 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <h4 className="text-sm font-black text-charcoal">{arch.archetype_label}</h4>
                      <span className="px-2 py-0.5 rounded bg-ivory border border-gray-200 font-mono text-[10px] text-gray-600">
                        {arch.canonical_customer_id}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-2 bg-ivory p-2.5 rounded-xl">
                      <div><span className="text-gray-500 block">Orders</span><strong>{arch.total_orders}</strong></div>
                      <div><span className="text-gray-500 block">RFM Segment</span><strong>{arch.rfm_segment}</strong></div>
                      <div><span className="text-gray-500 block">Spend</span><strong>{arch.total_spend != null ? formatINR(arch.total_spend) : 'N/A'}</strong></div>
                    </div>
                    {arch.preferred_shopping_period && (
                      <p className="text-gray-600"><strong>Preferred Period:</strong> {arch.preferred_shopping_period}</p>
                    )}
                    {arch.preferred_categories?.length > 0 && (
                      <p className="text-gray-600">
                        <strong>Top Aisles:</strong> {arch.preferred_categories.map((c) => c.category_name).join(', ')}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
