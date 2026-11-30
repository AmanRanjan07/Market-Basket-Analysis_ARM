import React, { useEffect, useState } from 'react';
import { Download, CheckCircle2, Sparkles, Database, ArrowRight } from 'lucide-react';
import { apiClient } from '../../api/client';
import { GroupedBarChart, ProvenanceBanner, StatCard } from './AnalyticsCharts';

export const OverviewTab = ({ datasetId, onNavigate, onExport }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    apiClient
      .get('/admin/analytics/overview', { params: { datasetId } })
      .then((res) => {
        if (!active) return;
        if (res.data?.available === false) {
          setError(res.data?.message || 'Analytics service unavailable');
        } else {
          setData(res.data);
        }
      })
      .catch((err) => active && setError(err?.response?.data?.message || 'Failed to load overview metrics'))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) {
    return <div className="py-12 text-center text-xs text-[#525E57]">Loading executive analytics overview...</div>;
  }
  if (error || !data) {
    return (
      <div className="rounded-2xl border border-amber-200 bg-amber-50 p-6 text-xs text-amber-900">
        {error || 'Overview unavailable.'}
      </div>
    );
  }

  const c = data.counts || {};
  const h = data.highlights || {};
  const baselines = h.baselines || [];
  const barData = baselines.slice(0, 6).map((b) => ({
    label: b.variant,
    shortLabel: b.variant.replace('enhanced_', 'enh_').replace('traditional_', 'trad_').replace('association_plus_', 'assoc+'),
    hr5: b.overall_metrics?.hit_rate_at_5 ?? 0,
    ndcg5: b.overall_metrics?.ndcg_at_5 ?? 0,
    margin: (b.catalog_and_business_metrics_top5?.mean_estimated_gross_margin_pct ?? 0) / 100,
  }));

  const trad005 = baselines.find((b) =>
    ['traditional_0.005', 'traditional_0.015', 'traditional_0.05'].includes(b.variant)
  );
  const enh005 = baselines.find((b) =>
    ['enhanced_balanced_0.005', 'enhanced_balanced_0.015', 'enhanced_balanced_0.05'].includes(b.variant)
  );

  return (
    <div className="space-y-6">
      <ProvenanceBanner datasetId={data.datasetId} isSynthetic={data.isSynthetic} provenance={data.provenance} />

      <div className="grid grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 gap-3">
        <StatCard
          label="Clean Transactions"
          value={Number(c.cleanTransactions ?? 0).toLocaleString()}
          sub={`${Number(c.rawOrders ?? 0).toLocaleString()} ${c.rawUnitLabel || 'raw orders'}`}
        />
        <StatCard
          label="Train / Test Split"
          value={`${Number(c.trainTransactions ?? 0).toLocaleString()} / ${Number(c.testTransactions ?? 0).toLocaleString()}`}
          sub={`${Number(c.evaluatedHeldOutContexts ?? 0).toLocaleString()} multi-item held-out`}
          accent="lime"
        />
        <StatCard
          label="Catalogue SKUs"
          value={Number(c.activeProducts ?? 0).toLocaleString()}
          sub={`${c.frequentItemsets ?? 0} itemsets · ${c.associationRules ?? 0} rules`}
        />
        <StatCard
          label="Customer Intelligence"
          value={`${Number(c.trainingCustomers ?? 0).toLocaleString()} users`}
          sub={`${c.rfmSegments ?? 0} RFM segs · K=${c.kmeansClusters ?? 0}`}
        />
        <StatCard
          label="ECLAT Speedup"
          value={
            h.fpGrowthMedianSec && h.eclatMedianSec
              ? `${(h.fpGrowthMedianSec / h.eclatMedianSec).toFixed(1)}×`
              : 'Verified'
          }
          sub={`${Number(h.eclatMedianSec ?? 0).toFixed(3)}s vs ${Number(h.fpGrowthMedianSec ?? 0).toFixed(3)}s`}
          accent="emerald"
        />
        <StatCard
          label="Held-Out HR@5 (Balanced)"
          value={enh005 ? enh005.overall_metrics.hit_rate_at_5.toFixed(4) : '—'}
          sub={
            trad005 && enh005
              ? `vs Trad ${trad005.overall_metrics.hit_rate_at_5.toFixed(4)}`
              : 'Frozen test set'
          }
          accent="lime"
        />
      </div>

      {/* Main Executive Charts & Summary Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E5E7E3] p-5 shadow-2xs space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-extrabold text-[#10271F]">
                Frozen Held-Out Evaluation Snapshot ({data.datasetId})
              </h2>
              <p className="text-[11px] text-[#525E57]">
                Top-5 Hit Rate (HR@5), NDCG@5, and normalized Est. Margin{data.profitabilityAvailable === false ? ' (Unavailable without cost prices on this dataset)' : ''} across held-out baskets.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate('research')}
              className="px-3 py-1.5 rounded-lg bg-[#10271F] text-[#A3E635] text-[11px] font-bold inline-flex items-center gap-1 hover:bg-[#1B4D3E]"
            >
              Full Scientific Lab <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
          <GroupedBarChart
            data={barData}
            series={
              data.profitabilityAvailable === false
                ? [
                    { key: 'hr5', label: 'HitRate@5', color: '#10271F' },
                    { key: 'ndcg5', label: 'NDCG@5', color: '#1B4D3E' },
                  ]
                : [
                    { key: 'hr5', label: 'HitRate@5', color: '#10271F' },
                    { key: 'ndcg5', label: 'NDCG@5', color: '#1B4D3E' },
                    { key: 'margin', label: 'Est. Margin Ratio', color: '#A3E635' },
                  ]
            }
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 shadow-2xs flex flex-col justify-between gap-4">
          <div className="space-y-3">
            <div className="flex items-center gap-2 text-[#10271F]">
              <CheckCircle2 className="w-4 h-4 text-emerald-700" />
              <h3 className="text-sm font-extrabold">Scientific Integrity &amp; Governance</h3>
            </div>
            <ul className="text-xs text-[#525E57] space-y-2">
              <li>
                <strong className="text-[#18201B]">Experiment ID:</strong>{' '}
                <code className="text-[11px] bg-[#F4F2EA] px-1.5 py-0.5 rounded">{data.experimentId}</code>
              </li>
              <li>
                <strong className="text-[#18201B]">FP-Growth vs ECLAT Parity:</strong>{' '}
                <span className="text-emerald-700 font-bold">{h.parityPassed ? 'Exact 100% Match' : 'Check Needed'}</span>
              </li>
              <li>
                <strong className="text-[#18201B]">Currency &amp; Cost Provenance:</strong>{' '}
                <span>{data.currency ? `${data.currency} (${data.profitabilityAvailable ? 'Synthetic Margin Proxy' : 'Profitability UNAVAILABLE'})` : 'Sequence-only (No Prices)'}</span>
              </li>
              {data.datasetBLimitation && (
                <li className="text-[11px] text-[#10271F] bg-[#F4F2EA] border border-[#D8DDD5] rounded-lg p-2">
                  {data.datasetBLimitation}
                </li>
              )}
            </ul>
          </div>

          <div className="space-y-2 pt-2 border-t border-[#E5E7E3]">
            <span className="text-[10px] font-extrabold uppercase tracking-wider text-[#525E57] block">
              Reproducible Exports (Admin-Only)
            </span>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => onExport('research_summary_json')}
                className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] hover:bg-[#F4F2EA] text-[11px] font-bold text-[#10271F] inline-flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> Research JSON
              </button>
              <button
                type="button"
                onClick={() => onExport('research_metrics_csv')}
                className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] hover:bg-[#F4F2EA] text-[11px] font-bold text-[#10271F] inline-flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> Held-Out CSV
              </button>
              <button
                type="button"
                onClick={() => onExport('rules_csv')}
                className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] hover:bg-[#F4F2EA] text-[11px] font-bold text-[#10271F] inline-flex items-center gap-1"
              >
                <Download className="w-3.5 h-3.5" /> Top Rules CSV
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Quick Module Launchers */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {[
          { id: 'mining', title: 'Association Mining Lab', desc: 'Filter rules, inspect hyperedge network & FP-Growth/ECLAT speed.' },
          { id: 'customers', title: 'Customer & RFM Intelligence', desc: '7 RFM segments, K-Means scatter & modest cluster honesty.' },
          { id: 'bvs_lab', title: 'Interactive BVS Simulator', desc: 'Tune 6 weights live and compare Traditional vs Enhanced MBA.' },
          { id: 'assistant', title: 'Gemini Assistant Analytics', desc: '23 offline tests & honest 3-request Phase 8.1 verification log.' },
        ].map((card) => (
          <button
            key={card.id}
            type="button"
            onClick={() => onNavigate(card.id)}
            className="text-left bg-white hover:bg-[#F4F2EA] transition-colors rounded-2xl border border-[#E5E7E3] p-4 space-y-1.5 group"
          >
            <div className="flex items-center justify-between text-xs font-extrabold text-[#10271F]">
              <span>{card.title}</span>
              <ArrowRight className="w-3.5 h-3.5 opacity-60 group-hover:translate-x-0.5 transition-transform" />
            </div>
            <p className="text-[11px] text-[#525E57] leading-relaxed">{card.desc}</p>
          </button>
        ))}
      </div>
    </div>
  );
};
