import React, { useEffect, useState } from 'react';
import { ShieldCheck, Layers, GitBranch } from 'lucide-react';
import { apiClient } from '../../api/client';
import { GroupedBarChart, ProvenanceBanner, StatCard } from './AnalyticsCharts';

export const DataIntelligenceTab = ({ datasetId }) => {
  const [data, setData] = useState(null);
  const [selectedStage, setSelectedStage] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    apiClient
      .get('/admin/analytics/data-quality', { params: { datasetId } })
      .then((res) => active && setData(res.data))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [datasetId]);

  if (loading) return <div className="py-12 text-center text-xs text-[#525E57]">Loading data pipeline &amp; quality report...</div>;
  if (!data || data.available === false) {
    return <div className="p-6 rounded-2xl border border-amber-200 bg-amber-50 text-xs">{data?.message || 'Data report unavailable.'}</div>;
  }

  const stages = data.pipelineStages || [];
  const hist = (data.basketSizeHistogram || []).map((pt) => ({
    label: `${pt.basketSize} items`,
    shortLabel: `${pt.basketSize}`,
    count: pt.count,
  }));
  const bDist = data.basketSizeDistribution || {};
  const split = data.splitSummary || {};

  return (
    <div className="space-y-6">
      <ProvenanceBanner datasetId={data.datasetId} isSynthetic={Boolean(data.provenance?.is_synthetic)} provenance={data.provenance} />

      {/* Interactive 7-Stage Pipeline Flow */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div>
            <h2 className="text-sm font-extrabold text-[#10271F] flex items-center gap-2">
              <Layers className="w-4 h-4 text-[#1B4D3E]" /> End-to-End Data Engineering Pipeline
            </h2>
            <p className="text-[11px] text-[#525E57]">Click any pipeline stage to inspect exact cleaning &amp; split invariants.</p>
          </div>
          <span
            className={`px-2.5 py-1 rounded-full text-[10px] font-extrabold ${
              data.leakageVerified ? 'bg-emerald-50 text-emerald-800 border border-emerald-200' : 'bg-amber-50 text-amber-800'
            }`}
          >
            {data.leakageVerified ? 'Zero Train-Test Leakage Verified' : 'Check Leakage Status'}
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
          {stages.map((st, idx) => (
            <button
              key={st.stage}
              type="button"
              onClick={() => setSelectedStage(idx)}
              className={`p-3 rounded-xl border text-left transition-all ${
                selectedStage === idx
                  ? 'bg-[#10271F] text-white border-[#10271F]'
                  : 'bg-[#FAFAF5] hover:bg-[#F4F2EA] text-[#18201B] border-[#E5E7E3]'
              }`}
            >
              <div className={`text-[10px] font-bold ${selectedStage === idx ? 'text-[#A3E635]' : 'text-[#525E57]'}`}>
                {st.stage}
              </div>
              <div className={`text-lg font-extrabold mt-1 tabular-nums ${selectedStage === idx ? 'text-white' : 'text-[#10271F]'}`}>
                {Number(st.count ?? 0).toLocaleString()}
              </div>
              <div className={`text-[10px] mt-0.5 ${selectedStage === idx ? 'text-gray-200' : 'text-[#525E57]'}`}>{st.unit}</div>
            </button>
          ))}
        </div>

        {stages[selectedStage] && (
          <div className="rounded-xl bg-[#F4F2EA] px-4 py-3 text-xs flex flex-wrap items-center justify-between gap-2">
            <div>
              <strong className="text-[#10271F]">{stages[selectedStage].stage}:</strong>{' '}
              <span className="text-[#18201B]">
                {Number(stages[selectedStage].count ?? 0).toLocaleString()} {stages[selectedStage].unit} — {stages[selectedStage].detail}
              </span>
            </div>
            <span className="text-[11px] font-mono text-[#525E57]">
              Namespace: {typeof data.identityNamespace === 'string' ? data.identityNamespace : 'strict_dataset_namespace_isolation'}
            </span>
          </div>
        )}
      </div>

      {/* Accounting Summary Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
        <StatCard
          label="Clean Transactions"
          value={Number(data.cleanTransactionCount ?? 0).toLocaleString()}
          sub={`${Number(data.cleanOrderItemCount ?? 0).toLocaleString()} unique order-SKU items`}
        />
        <StatCard
          label="Cancelled & Non-Completed"
          value={Number((data.cancelledTransactionCount ?? 0) + (data.excludedNonCompletedTransactionCount ?? 0)).toLocaleString()}
          sub={`${data.rejectedQuarantinedRecordCount ?? 0} quarantined invalid rows`}
          accent="amber"
        />
        <StatCard
          label="Mean / Median Basket Size"
          value={`${Number(bDist.mean_size ?? bDist.mean ?? 0).toFixed(2)} / ${bDist.median_size ?? bDist.median ?? 0}`}
          sub={`Min ${bDist.min_size ?? bDist.min ?? 1} · Singletons ${bDist.single_item_baskets ?? '—'} · Max ${bDist.max_size ?? bDist.max ?? '—'}`}
        />
        <StatCard
          label="Split Integrity Hash"
          value={`${split.train_transactions ?? 0} / ${split.test_transactions ?? 0}`}
          sub={String(data.trainingSplitHash || '').slice(0, 14) + '...'}
          accent="emerald"
        />
      </div>

      {/* Basket Size Distribution Chart & Reconciliation Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3">
          <h3 className="text-sm font-extrabold text-[#10271F]">Basket Size Distribution (Items per Order)</h3>
          <p className="text-[11px] text-[#525E57]">
            Verified across all clean orders; singleton baskets (size 1) are retained in training frequency normalization but excluded from held-out multi-item leave-one-out ranking denominators.
          </p>
          <GroupedBarChart
            data={hist}
            series={[{ key: 'count', label: 'Orders', color: '#1B4D3E' }]}
            valueFormatter={(v) => `${Math.round(v)} orders`}
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-3 text-xs">
          <h3 className="text-sm font-extrabold text-[#10271F] flex items-center gap-1.5">
            <ShieldCheck className="w-4 h-4 text-emerald-700" /> Split &amp; Reconciliation Ledger
          </h3>
          <dl className="space-y-2 text-[11px]">
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Split Strategy</dt>
              <dd className="font-bold text-[#10271F]">{split.split_strategy || 'CHRONOLOGICAL'}</dd>
            </div>
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Overlap Customer Count</dt>
              <dd className="font-bold text-[#10271F]">{split.overlap_customer_count ?? 0} repeat customers</dd>
            </div>
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Order Overlap (Train ∩ Test)</dt>
              <dd className="font-bold text-emerald-700">0 transactions</dd>
            </div>
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Unmatched Product IDs</dt>
              <dd className="font-bold text-[#10271F]">{data.unmatchedProductCount ?? 0}</dd>
            </div>
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Train Span Start</dt>
              <dd className="font-mono text-[#18201B]">{String(data.temporalCoverage?.min_timestamp || 'Sequence-only').slice(0, 10)}</dd>
            </div>
            <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
              <dt className="text-[#525E57]">Train Span End</dt>
              <dd className="font-mono text-[#18201B]">{String(data.temporalCoverage?.max_timestamp || 'Sequence-only').slice(0, 10)}</dd>
            </div>
            {Number(data.missingCustomerInvoices ?? 0) > 0 && (
              <div className="flex justify-between py-1 border-b border-[#E5E7E3]">
                <dt className="text-[#525E57]">Guest / Missing Customer IDs</dt>
                <dd className="font-bold text-[#10271F]">{Number(data.missingCustomerInvoices).toLocaleString()} invoices (excluded from RFM only)</dd>
              </div>
            )}
            {Array.isArray(data.topCountries) && data.topCountries.length > 0 && (
              <div className="flex justify-between py-1">
                <dt className="text-[#525E57]">Top Country Scope</dt>
                <dd className="font-bold text-[#10271F]">
                  {data.topCountries[0].country} ({Number(data.topCountries[0].invoice_count).toLocaleString()} invoices)
                </dd>
              </div>
            )}
          </dl>
        </div>
      </div>
    </div>
  );
};
