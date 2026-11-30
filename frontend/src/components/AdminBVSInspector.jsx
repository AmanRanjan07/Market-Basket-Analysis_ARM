import React, { useState, useEffect, useCallback } from 'react';
import {
  Sliders,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
  BarChart3,
  Layers,
  ShieldAlert,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import { apiClient } from '../api/client';

const SAMPLE_BASKETS = [
  { label: 'Basmati Rice (BIQ-001)', skus: 'BIQ-001' },
  { label: 'Dairy + Bread (BIQ-044, BIQ-023)', skus: 'BIQ-044, BIQ-023' },
  { label: 'Cooking Oil (BIQ-091)', skus: 'BIQ-091' },
  { label: 'Tea + Biscuits (BIQ-061, BIQ-021)', skus: 'BIQ-061, BIQ-021' },
];

const COMP_META = [
  { key: 'association_strength', short: 'A', label: 'Association Strength', color: 'bg-emerald-600' },
  { key: 'customer_relevance', short: 'R', label: 'Customer Relevance', color: 'bg-sky-600' },
  { key: 'profitability', short: 'P', label: 'Est. Margin (Admin)', color: 'bg-amber-600' },
  { key: 'stability', short: 'S', label: 'Temporal Stability', color: 'bg-indigo-600' },
  { key: 'novelty', short: 'N', label: 'Novelty', color: 'bg-fuchsia-600' },
  { key: 'temporal_relevance', short: 'T', label: 'Contextual Fit', color: 'bg-teal-600' },
];

const fmtPct = (v) => (v == null ? 'N/A' : `${(v * 100).toFixed(1)}%`);
const fmtNum = (v, d = 3) => (v == null ? 'N/A' : Number(v).toFixed(d));

export const AdminBVSInspector = () => {
  const [datasetId, setDatasetId] = useState('basketiq_synthetic');
  const [subTab, setSubTab] = useState('compare');
  const [basketInput, setBasketInput] = useState('BIQ-001');
  const [customerId, setCustomerId] = useState('');
  const [contextKey, setContextKey] = useState('period:MORNING');
  const [weightProfile, setWeightProfile] = useState('balanced');

  const [meta, setMeta] = useState(null);
  const [configs, setConfigs] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [valSummary, setValSummary] = useState(null);
  const [selectedSku, setSelectedSku] = useState(null);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);

  const loadStaticMeta = useCallback(async () => {
    try {
      const [cfgRes, metaRes, valRes] = await Promise.all([
        apiClient.get('/admin/enhanced-mba/configurations'),
        apiClient.get(`/admin/enhanced-mba/metadata?datasetId=${datasetId}`),
        apiClient.get(`/admin/enhanced-mba/validation-summary?datasetId=${datasetId}`),
      ]);
      if (cfgRes.data?.data?.available) {
        setConfigs(cfgRes.data.data.configurations);
      }
      if (metaRes.data?.data?.available) {
        const d = metaRes.data.data.data;
        setMeta(d);
        if (datasetId === 'basketiq_synthetic' && d?.demoArchetypes?.length > 0) {
          setCustomerId((prev) => prev || d.demoArchetypes[0].canonical_customer_id);
        } else {
          setCustomerId('');
        }
      }
      if (valRes.data?.data?.available) {
        setValSummary(valRes.data.data.summary);
      }
    } catch {
      setErrorMsg('Failed to load Phase 6 metadata.');
    }
  }, [datasetId]);

  const runComparison = useCallback(async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const items = basketInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const res = await apiClient.post('/admin/enhanced-mba/compare', {
        datasetId,
        basketItems: items,
        customerId: customerId || null,
        contextKey: contextKey || null,
        weightProfile,
        limit: 6,
      });
      const payload = res.data?.data;
      if (payload?.available && payload?.comparison) {
        setComparison(payload.comparison);
        const firstEnh = payload.comparison.enhancedRecommendations?.[0];
        setSelectedSku(firstEnh?.sku || firstEnh?.canonicalProductId || null);
      } else {
        setComparison(null);
        setErrorMsg(payload?.reason || 'Enhanced MBA comparison unavailable');
      }
    } catch (err) {
      setErrorMsg(err.response?.data?.message || 'Comparison query failed');
    } finally {
      setLoading(false);
    }
  }, [datasetId, basketInput, customerId, contextKey, weightProfile]);

  useEffect(() => {
    loadStaticMeta();
  }, [loadStaticMeta]);

  useEffect(() => {
    runComparison();
  }, [runComparison]);

  const demoArchetypes = meta?.demoArchetypes || [];
  const weightProfiles = configs?.weightProfiles || {};
  const contextOptions = configs?.contextOptions || [];
  const enhList = comparison?.enhancedRecommendations || [];
  const tradList = comparison?.traditionalRecommendations || [];
  const selectedRec =
    enhList.find((r) => r.sku === selectedSku || r.canonicalProductId === selectedSku) || enhList[0] || null;
  const breakdown = selectedRec?.adminBreakdown;

  const valSynth = valSummary?.validation?.by_min_support || {};
  const ablationList = valSummary?.ablation?.by_min_support?.['min_support_0.005'] || [];
  const sensMap = valSummary?.weightSensitivity?.by_min_support?.['min_support_0.005'] || {};

  return (
    <div className="space-y-5">
      {/* Banner & Controls */}
      <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-gray-100 pb-4">
          <div>
            <div className="flex items-center gap-2">
              <Sparkles className="w-5 h-5 text-brand-700" />
              <h2 className="text-base font-extrabold text-gray-900">
                Enhanced MBA &amp; Composite Business Value Score (Phase 6)
              </h2>
              <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-amber-100 text-amber-800 border border-amber-200">
                Admin Inspection · Cost/Margin Visible Here Only
              </span>
            </div>
            <p className="text-xs text-gray-600 mt-1">
              Side-by-side comparison of Traditional FP-Growth ranking versus 6-component BVS
              (Association A, Customer Relevance R, Synthetic Gross Margin P, Temporal Stability S, Novelty N, Context T).
            </p>
          </div>

          <div className="flex items-center gap-2">
            <select
              aria-label="Dataset"
              value={datasetId}
              onChange={(e) => {
                const ds = e.target.value;
                setDatasetId(ds);
                if (ds === 'legacy_instacart') {
                  setBasketInput('instacart:24852');
                  setContextKey('');
                  setCustomerId('');
                } else {
                  setBasketInput('BIQ-001');
                  setContextKey('period:MORNING');
                }
              }}
              className="text-xs font-bold border border-gray-200 rounded-xl px-3 py-2 bg-gray-50"
            >
              <option value="basketiq_synthetic">BasketIQ Synthetic (180 SKUs)</option>
              <option value="legacy_instacart">Legacy Instacart Sample (225 train)</option>
            </select>
            <button
              onClick={runComparison}
              className="px-3 py-2 rounded-xl bg-brand-900 text-limeaccent text-xs font-bold flex items-center gap-1.5"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Re-score
            </button>
          </div>
        </div>

        {/* Sub-tab toggle */}
        <div className="flex gap-2">
          <button
            onClick={() => setSubTab('compare')}
            className={`px-3.5 py-2 rounded-xl text-xs font-extrabold flex items-center gap-1.5 ${
              subTab === 'compare'
                ? 'bg-brand-900 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <Sliders className="w-3.5 h-3.5" /> Live Traditional vs Enhanced Inspector
          </button>
          <button
            onClick={() => setSubTab('validation')}
            className={`px-3.5 py-2 rounded-xl text-xs font-extrabold flex items-center gap-1.5 ${
              subTab === 'validation'
                ? 'bg-brand-900 text-white'
                : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
            }`}
          >
            <BarChart3 className="w-3.5 h-3.5" /> Sub-Validation, Ablation &amp; Sensitivity
          </button>
        </div>

        {subTab === 'compare' && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3 pt-1">
            <div>
              <label className="text-[11px] font-bold text-gray-600 block mb-1">Basket SKU(s) / ID(s)</label>
              <input
                type="text"
                value={basketInput}
                onChange={(e) => setBasketInput(e.target.value)}
                placeholder="e.g. BIQ-001, BIQ-044"
                className="w-full px-3 py-2 text-xs font-semibold rounded-xl border border-gray-200"
              />
              {datasetId === 'basketiq_synthetic' && (
                <div className="flex flex-wrap gap-1 mt-1.5">
                  {SAMPLE_BASKETS.map((sb) => (
                    <button
                      key={sb.skus}
                      type="button"
                      onClick={() => setBasketInput(sb.skus)}
                      className="text-[10px] px-2 py-0.5 rounded bg-gray-100 hover:bg-brand-50 text-gray-700 font-semibold"
                    >
                      {sb.label}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div>
              <label className="text-[11px] font-bold text-gray-600 block mb-1">
                Demo Customer Archetype {datasetId === 'basketiq_synthetic' ? '(Synthetic)' : '(N/A)'}
              </label>
              <select
                value={customerId}
                disabled={datasetId !== 'basketiq_synthetic'}
                onChange={(e) => setCustomerId(e.target.value)}
                className="w-full px-3 py-2 text-xs font-semibold rounded-xl border border-gray-200 bg-white disabled:bg-gray-100"
              >
                <option value="">Anonymous / Cold-Start Guest</option>
                {demoArchetypes.map((d) => (
                  <option key={d.canonical_customer_id} value={d.canonical_customer_id}>
                    {d.archetype_label} ({d.rfm_segment})
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-[11px] font-bold text-gray-600 block mb-1">Shopping Context (Asia/Kolkata)</label>
              <select
                value={contextKey}
                disabled={datasetId !== 'basketiq_synthetic'}
                onChange={(e) => setContextKey(e.target.value)}
                className="w-full px-3 py-2 text-xs font-semibold rounded-xl border border-gray-200 bg-white disabled:bg-gray-100"
              >
                <option value="">None (Omit Context T)</option>
                {contextOptions.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="text-[11px] font-bold text-gray-600 block mb-1">BVS Weight Configuration</label>
              <select
                value={weightProfile}
                onChange={(e) => setWeightProfile(e.target.value)}
                className="w-full px-3 py-2 text-xs font-semibold rounded-xl border border-gray-200 bg-white"
              >
                {Object.values(weightProfiles).map((wp) => (
                  <option key={wp.name} value={wp.name}>
                    {wp.name} (A={wp.weights.association_strength}, R={wp.weights.customer_relevance}, P={wp.weights.profitability})
                  </option>
                ))}
              </select>
            </div>
          </div>
        )}
      </div>

      {errorMsg && (
        <div className="bg-red-50 border border-red-200 text-red-700 text-xs font-semibold p-4 rounded-2xl flex items-center gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Side-by-Side Comparison */}
      {subTab === 'compare' && comparison && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          {/* Left: Traditional MBA */}
          <div className="lg:col-span-4 bg-white rounded-2xl border border-gray-200 p-4 space-y-3">
            <div className="border-b border-gray-100 pb-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-gray-500">
                Traditional FP-Growth Ranking
              </h3>
              <p className="text-[11px] text-gray-500">
                Sorted strictly by Confidence &rarr; Lift &rarr; Support ({comparison.candidateCount} eligible rules)
              </p>
            </div>
            {tradList.length === 0 ? (
              <p className="text-xs text-gray-500 py-6 text-center">No qualifying association rules match this basket.</p>
            ) : (
              <div className="space-y-2">
                {tradList.map((r, idx) => (
                  <div
                    key={r.canonicalProductId}
                    className="p-3 rounded-xl border border-gray-100 bg-gray-50/70 flex items-center justify-between gap-2"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-1.5">
                        <span className="text-[11px] font-black px-1.5 py-0.5 rounded bg-gray-200 text-gray-800">
                          #{idx + 1}
                        </span>
                        <span className="text-xs font-bold text-gray-900 truncate">{r.productName}</span>
                      </div>
                      <p className="text-[10px] text-gray-500 mt-1">
                        {r.sku || r.canonicalProductId} · Conf {fmtPct(r.confidence)} · Lift {fmtNum(r.lift, 2)}x · Supp {fmtPct(r.support)}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Middle: Enhanced MBA */}
          <div className="lg:col-span-4 bg-white rounded-2xl border border-brand-200 p-4 space-y-3">
            <div className="border-b border-gray-100 pb-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-brand-800">
                Enhanced MBA Ranking ({comparison.weightProfile})
              </h3>
              <p className="text-[11px] text-gray-500">
                Click any item to audit full 6-component BVS reconciliation
              </p>
            </div>
            {enhList.length === 0 ? (
              <p className="text-xs text-gray-500 py-6 text-center">No qualifying rules for this basket.</p>
            ) : (
              <div className="space-y-2">
                {enhList.map((r) => {
                  const delta = (r.traditionalRank || r.enhancedRank) - r.enhancedRank;
                  const isSel = selectedRec?.canonicalProductId === r.canonicalProductId;
                  return (
                    <button
                      type="button"
                      key={r.canonicalProductId}
                      onClick={() => setSelectedSku(r.sku || r.canonicalProductId)}
                      className={`w-full text-left p-3 rounded-xl border transition-all ${
                        isSel
                          ? 'border-brand-700 bg-brand-50/70 ring-1 ring-brand-700'
                          : 'border-gray-100 bg-white hover:bg-gray-50'
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5 min-w-0">
                          <span className="text-[11px] font-black px-1.5 py-0.5 rounded bg-brand-900 text-limeaccent">
                            #{r.enhancedRank}
                          </span>
                          <span className="text-xs font-bold text-gray-900 truncate">{r.productName}</span>
                        </div>
                        <span className="text-xs font-black text-brand-900 shrink-0">
                          BVS {r.businessValueScore100}
                        </span>
                      </div>
                      <div className="flex items-center justify-between text-[10px] text-gray-600 mt-1.5">
                        <span>Trad #{r.traditionalRank} · Coverage {fmtPct(r.evidenceCoverage)}</span>
                        {delta > 0 ? (
                          <span className="text-emerald-700 font-extrabold flex items-center">
                            <ArrowUpRight className="w-3 h-3" /> +{delta}
                          </span>
                        ) : delta < 0 ? (
                          <span className="text-rose-600 font-extrabold flex items-center">
                            <ArrowDownRight className="w-3 h-3" /> {delta}
                          </span>
                        ) : (
                          <span className="text-gray-400 font-bold flex items-center">
                            <Minus className="w-3 h-3" /> 0
                          </span>
                        )}
                      </div>
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          {/* Right: 6-Component BVS Breakdown */}
          <div className="lg:col-span-4 bg-white rounded-2xl border border-gray-200 p-4 space-y-3">
            <div className="border-b border-gray-100 pb-2">
              <h3 className="text-xs font-extrabold uppercase tracking-wider text-gray-700 flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5 text-brand-700" /> BVS Score Reconciliation
              </h3>
              {selectedRec && (
                <p className="text-[11px] text-gray-600 mt-0.5 truncate">
                  {selectedRec.productName} · Rule {selectedRec.ruleId}
                </p>
              )}
            </div>

            {!breakdown ? (
              <p className="text-xs text-gray-500 py-6 text-center">Select a candidate to inspect BVS components.</p>
            ) : (
              <div className="space-y-3 text-xs">
                <div className="flex items-center justify-between bg-gray-900 text-white rounded-xl p-3">
                  <div>
                    <p className="text-[10px] uppercase tracking-wider text-gray-300">Composite BVS</p>
                    <p className="text-lg font-black text-limeaccent">{breakdown.bvs100} / 100</p>
                  </div>
                  <div className="text-right text-[10px] text-gray-300">
                    <p>Coverage: {(breakdown.evidenceCoverage * 100).toFixed(0)}%</p>
                    <p>{breakdown.renormalized ? 'Weights Renormalized' : 'All 6 Signals Active'}</p>
                  </div>
                </div>

                <div className="space-y-2">
                  {COMP_META.map((c) => {
                    const score = breakdown.componentScores?.[c.key];
                    const detail = breakdown.componentDetails?.[c.key] || {};
                    const avail = score != null;
                    const effW = breakdown.effectiveWeights?.[c.key] || 0;
                    const contrib = breakdown.componentContributions?.[c.key] || 0;
                    return (
                      <div key={c.key} className="space-y-1">
                        <div className="flex justify-between text-[11px]">
                          <span className="font-bold text-gray-800">
                            {c.short} · {c.label}
                          </span>
                          <span className="text-gray-600 font-semibold">
                            {avail
                              ? `${fmtNum(score)} × ${(effW * 100).toFixed(1)}% = +${(contrib * 100).toFixed(2)}`
                              : `UNAVAILABLE (${detail.reason || 'omitted'})`}
                          </span>
                        </div>
                        <div className="w-full h-2 bg-gray-100 rounded-full overflow-hidden">
                          <div
                            className={`h-full ${avail ? c.color : 'bg-gray-300'}`}
                            style={{ width: `${avail ? Math.round(score * 100) : 0}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>

                {breakdown.profitabilityDetails?.available && (
                  <div className="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-[11px] text-amber-900">
                    <p className="font-bold">Admin-Only Simulated Profitability</p>
                    <p>
                      Est. Gross Margin: {breakdown.profitabilityDetails.estimatedGrossMarginPct}% · Source:{' '}
                      <span className="font-mono font-bold">{breakdown.profitabilityDetails.costPriceSource}</span>
                    </p>
                  </div>
                )}

                <div className="p-2.5 rounded-xl bg-gray-50 border border-gray-200 text-[11px] text-gray-700">
                  <p className="font-bold text-gray-900">Customer-Safe Explanation</p>
                  <p className="mt-0.5">{selectedRec.reason}</p>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Validation, Ablation & Sensitivity Summary */}
      {subTab === 'validation' && (
        <div className="space-y-5">
          {datasetId !== 'basketiq_synthetic' ? (
            <div className="bg-white rounded-2xl border border-gray-200 p-6 text-xs text-gray-700">
              <p className="font-bold text-gray-900 mb-1">Chronological Validation Not Applicable on Legacy Dataset A</p>
              <p>{valSummary?.validation?.note || 'Legacy Instacart sample lacks timestamps and unit cost prices.'}</p>
            </div>
          ) : (
            <>
              {/* Split guard banner */}
              <div className="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 text-xs text-emerald-900">
                <p className="font-extrabold">Strictly Leakage-Free Internal Sub-Validation (Training Split Only)</p>
                <p className="mt-0.5">
                  Sub-train: <b>{valSummary?.validation?.split_metadata?.sub_train_transactions}</b> orders &rarr; Sub-val:{' '}
                  <b>{valSummary?.validation?.split_metadata?.sub_val_transactions}</b> chronological orders (
                  <b>{valSummary?.validation?.split_metadata?.sub_val_evaluated_multi_item_baskets}</b> multi-item baskets).{' '}
                  <b>{valSummary?.validation?.split_metadata?.held_out_test_transactions_untouched}</b> held-out test transactions remain 100% untouched.
                </p>
              </div>

              {/* Traditional vs Enhanced */}
              <div className="bg-white rounded-2xl border border-gray-200 p-5 overflow-x-auto">
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-gray-700 mb-3">
                  Traditional vs Enhanced BVS (Balanced) Across Support Thresholds
                </h3>
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="border-b border-gray-200 text-gray-500 uppercase text-[10px]">
                      <th className="py-2 pr-3">Configuration</th>
                      <th className="py-2 px-3">Rules</th>
                      <th className="py-2 px-3">Availability</th>
                      <th className="py-2 px-3">Overall HR@5</th>
                      <th className="py-2 px-3">Cond. HR@5</th>
                      <th className="py-2 px-3">Overall NDCG@5</th>
                      <th className="py-2 px-3">Est. Gross Margin</th>
                      <th className="py-2 px-3">Mean Novelty</th>
                      <th className="py-2 pl-3">Top-5 Rerank %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-gray-100">
                    {Object.entries(valSynth).map(([suppK, block]) =>
                      ['traditional_mba', 'enhanced_mba_balanced'].map((mKey) => {
                        const row = block[mKey];
                        if (!row) return null;
                        return (
                          <tr key={`${suppK}-${mKey}`} className="hover:bg-gray-50">
                            <td className="py-2.5 pr-3 font-bold text-gray-900">
                              {suppK} · {mKey === 'traditional_mba' ? 'Traditional MBA' : 'Enhanced BVS'}
                            </td>
                            <td className="py-2.5 px-3">{block.subtrain_rule_count}</td>
                            <td className="py-2.5 px-3">{fmtPct(row.recommendation_availability_rate)}</td>
                            <td className="py-2.5 px-3 font-semibold">{fmtNum(row.overall_metrics?.hit_rate_at_5, 4)}</td>
                            <td className="py-2.5 px-3">{fmtNum(row.conditional_on_recommendation_metrics?.hit_rate_at_5, 4)}</td>
                            <td className="py-2.5 px-3">{fmtNum(row.overall_metrics?.ndcg_at_5, 4)}</td>
                            <td className="py-2.5 px-3 font-semibold text-amber-800">
                              {row.catalog_and_business_metrics_top5?.mean_estimated_gross_margin_pct?.toFixed(2)}%
                            </td>
                            <td className="py-2.5 px-3">{fmtNum(row.catalog_and_business_metrics_top5?.mean_novelty_score, 3)}</td>
                            <td className="py-2.5 pl-3">{fmtPct(row.catalog_and_business_metrics_top5?.top5_rerank_rate_vs_traditional)}</td>
                          </tr>
                        );
                      })
                    )}
                  </tbody>
                </table>
              </div>

              {/* Weight Sensitivity + Ablation */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
                <div className="bg-white rounded-2xl border border-gray-200 p-5 overflow-x-auto">
                  <h3 className="text-xs font-extrabold uppercase tracking-wider text-gray-700 mb-3">
                    Weight Profile Sensitivity (min_support = 0.005)
                  </h3>
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-gray-200 text-gray-500 uppercase text-[10px]">
                        <th className="py-2 pr-2">Profile</th>
                        <th className="py-2 px-2">HR@5</th>
                        <th className="py-2 px-2">Margin %</th>
                        <th className="py-2 px-2">Novelty</th>
                        <th className="py-2 pl-2">Jaccard vs Bal</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {Object.entries(sensMap).map(([name, r]) => (
                        <tr key={name}>
                          <td className="py-2 pr-2 font-bold">{name}</td>
                          <td className="py-2 px-2">{fmtNum(r.overall_metrics?.hit_rate_at_5, 4)}</td>
                          <td className="py-2 px-2">{r.catalog_and_business_metrics_top5?.mean_estimated_gross_margin_pct?.toFixed(2)}%</td>
                          <td className="py-2 px-2">{fmtNum(r.catalog_and_business_metrics_top5?.mean_novelty_score, 3)}</td>
                          <td className="py-2 pl-2">{fmtNum(r.top5_jaccard_vs_balanced, 3)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="bg-white rounded-2xl border border-gray-200 p-5 overflow-x-auto">
                  <h3 className="text-xs font-extrabold uppercase tracking-wider text-gray-700 mb-3">
                    Preliminary Ablation Summary (min_support = 0.005)
                  </h3>
                  <table className="w-full text-left text-xs border-collapse">
                    <thead>
                      <tr className="border-b border-gray-200 text-gray-500 uppercase text-[10px]">
                        <th className="py-2 pr-2">Variant</th>
                        <th className="py-2 px-2">HR@5</th>
                        <th className="py-2 px-2">NDCG@5</th>
                        <th className="py-2 px-2">Margin %</th>
                        <th className="py-2 pl-2">Novelty</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {ablationList.map((r) => (
                        <tr key={r.variant}>
                          <td className="py-1.5 pr-2 font-bold text-gray-900">{r.variant}</td>
                          <td className="py-1.5 px-2">{fmtNum(r.overall_metrics?.hit_rate_at_5, 4)}</td>
                          <td className="py-1.5 px-2">{fmtNum(r.overall_metrics?.ndcg_at_5, 4)}</td>
                          <td className="py-1.5 px-2">{r.catalog_and_business_metrics_top5?.mean_estimated_gross_margin_pct?.toFixed(2)}%</td>
                          <td className="py-1.5 pl-2">{fmtNum(r.catalog_and_business_metrics_top5?.mean_novelty_score, 3)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
};
