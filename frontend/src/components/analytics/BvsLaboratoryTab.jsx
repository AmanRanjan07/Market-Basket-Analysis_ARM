import React, { useEffect, useMemo, useState } from 'react';
import {
  Sliders,
  RotateCcw,
  ArrowUpRight,
  ArrowDownRight,
  Minus,
  Download,
  Calculator,
  Users,
  Clock,
  GitMerge,
  ChevronDown,
  ChevronUp,
  Package,
  AlertTriangle,
} from 'lucide-react';
import { apiClient } from '../../api/client';
import { ContributionWaterfall, ProvenanceBanner, RadarPolygon } from './AnalyticsCharts';

const DEFAULT_WEIGHTS = {
  balanced: { association_strength: 0.30, customer_relevance: 0.25, profitability: 0.15, stability: 0.10, novelty: 0.10, temporal_relevance: 0.10 },
  relevance_oriented: { association_strength: 0.30, customer_relevance: 0.40, profitability: 0.05, stability: 0.10, novelty: 0.05, temporal_relevance: 0.10 },
  business_oriented: { association_strength: 0.30, customer_relevance: 0.20, profitability: 0.25, stability: 0.15, novelty: 0.05, temporal_relevance: 0.05 },
  discovery_oriented: { association_strength: 0.30, customer_relevance: 0.20, profitability: 0.10, stability: 0.10, novelty: 0.20, temporal_relevance: 0.10 },
};

const COMP_LIST = [
  { key: 'association_strength', label: 'Association (A)', short: 'A', color: '#10271F' },
  { key: 'customer_relevance', label: 'Customer Rel (R)', short: 'R', color: '#0369A1' },
  { key: 'profitability', label: 'Est. Margin (P)', short: 'P', color: '#15803D' },
  { key: 'stability', label: 'Temporal Stab (S)', short: 'S', color: '#0F766E' },
  { key: 'novelty', label: 'Novelty (N)', short: 'N', color: '#B45309' },
  { key: 'temporal_relevance', label: 'Context (T)', short: 'T', color: '#7C3AED' },
];

const SAMPLE_BASKETS_BY_DS = {
  basketiq_synthetic: [
    { label: 'Dal-Chawal Staples (BIQ-001, BIQ-018)', skus: 'BIQ-001,BIQ-018' },
    { label: 'Chai & Dairy Morning (BIQ-049, BIQ-063)', skus: 'BIQ-049,BIQ-063' },
    { label: 'Home & Kitchen Care (BIQ-129, BIQ-137)', skus: 'BIQ-129,BIQ-137' },
    { label: 'Classic Basmati Solo (BIQ-001)', skus: 'BIQ-001' },
  ],
  uci_online_retail_ii: [
    { label: 'Regency Teacup Set (22697, 22699)', skus: '22697,22699' },
    { label: 'Regency Cakestand (22423)', skus: '22423' },
    { label: 'Lunch Bag Red Retrospot (20725, 22382)', skus: '20725,22382' },
    { label: 'Heart T-Light Holder (85123A)', skus: '85123A' },
  ],
};

export const BvsLaboratoryTab = ({ datasetId, onExport }) => {
  const defaultBasket = (ds) =>
    ds === 'legacy_instacart' ? 'instacart:24852' : ds === 'uci_online_retail_ii' ? '22697,22699' : 'BIQ-001,BIQ-018';
  const defaultCtx = (ds) => (ds === 'legacy_instacart' ? '' : ds === 'uci_online_retail_ii' ? 'period:AFTERNOON' : 'period:EVENING');

  const [basketText, setBasketText] = useState(defaultBasket(datasetId));
  const [customerId, setCustomerId] = useState('');
  const [contextKey, setContextKey] = useState(defaultCtx(datasetId));
  const [profile, setProfile] = useState('balanced');
  const [weights, setWeights] = useState(DEFAULT_WEIGHTS.balanced);
  const [limit, setLimit] = useState(6);
  const [simResult, setSimResult] = useState(null);
  const [ctxOptions, setCtxOptions] = useState(null);
  const [selectedSku, setSelectedSku] = useState(null);
  const [loading, setLoading] = useState(false);
  const [showMathGuide, setShowMathGuide] = useState(false);

  // Sub-experiments state
  const [expTab, setExpTab] = useState('audit');
  const [custA, setCustA] = useState('');
  const [custB, setCustB] = useState('');
  const [custCompare, setCustCompare] = useState(null);
  const [ctxA, setCtxA] = useState('period:MORNING');
  const [ctxB, setCtxB] = useState('period:EVENING');
  const [ctxCompare, setCtxCompare] = useState(null);
  const [expBusy, setExpBusy] = useState(false);

  useEffect(() => {
    setBasketText(defaultBasket(datasetId));
    setCustomerId('');
    setContextKey(defaultCtx(datasetId));
    setCustCompare(null);
    setCtxCompare(null);

    apiClient
      .get('/admin/analytics/bvs-lab/context-options', { params: { datasetId } })
      .then((res) => {
        setCtxOptions(res.data);
        const profs = res.data?.customerProfiles || [];
        setCustA(profs[0]?.customerId || '');
        const est = profs.find((p) => p.historyTier === 'ESTABLISHED_HISTORY') || profs[1] || profs[0];
        setCustB(est?.customerId || '');
      })
      .catch(() => setCtxOptions(null));
  }, [datasetId]);

  const rawWeightSum = useMemo(
    () => Object.values(weights).reduce((a, b) => a + Math.max(0, Number(b) || 0), 0),
    [weights]
  );

  const normalizedWeights = useMemo(() => {
    if (rawWeightSum <= 0) return DEFAULT_WEIGHTS.balanced;
    const out = {};
    Object.keys(weights).forEach((k) => {
      out[k] = Number((Math.max(0, Number(weights[k]) || 0) / rawWeightSum).toFixed(4));
    });
    return out;
  }, [weights, rawWeightSum]);

  const runSimulation = () => {
    if (rawWeightSum <= 0) return;
    setLoading(true);
    const items = basketText
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);
    apiClient
      .post('/admin/analytics/bvs-lab/simulate', {
        datasetId,
        basketItems: items.length ? items : [datasetId === 'legacy_instacart' ? 'instacart:24852' : 'BIQ-001'],
        customerId: customerId || null,
        contextKey: contextKey || null,
        weightProfile: profile,
        customWeights: normalizedWeights,
        limit: Number(limit),
      })
      .then((res) => {
        setSimResult(res.data);
        const first = res.data?.enhancedRecommendations?.[0];
        setSelectedSku(first?.canonicalProductId || null);
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    runSimulation();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasetId, profile, limit]);

  const runCustomerComparison = async () => {
    setExpBusy(true);
    try {
      const items = basketText.split(',').map((s) => s.trim()).filter(Boolean);
      const [resA, resB] = await Promise.all([
        apiClient.post('/admin/analytics/bvs-lab/simulate', {
          datasetId,
          basketItems: items,
          customerId: custA || null,
          contextKey: contextKey || null,
          weightProfile: profile,
          customWeights: normalizedWeights,
          limit: 6,
        }),
        apiClient.post('/admin/analytics/bvs-lab/simulate', {
          datasetId,
          basketItems: items,
          customerId: custB || null,
          contextKey: contextKey || null,
          weightProfile: profile,
          customWeights: normalizedWeights,
          limit: 6,
        }),
      ]);
      setCustCompare({ a: resA.data, b: resB.data });
    } finally {
      setExpBusy(false);
    }
  };

  const runContextComparison = async () => {
    setExpBusy(true);
    try {
      const items = basketText.split(',').map((s) => s.trim()).filter(Boolean);
      const [resA, resB] = await Promise.all([
        apiClient.post('/admin/analytics/bvs-lab/simulate', {
          datasetId,
          basketItems: items,
          customerId: customerId || null,
          contextKey: ctxA || null,
          weightProfile: profile,
          customWeights: normalizedWeights,
          limit: 6,
        }),
        apiClient.post('/admin/analytics/bvs-lab/simulate', {
          datasetId,
          basketItems: items,
          customerId: customerId || null,
          contextKey: ctxB || null,
          weightProfile: profile,
          customWeights: normalizedWeights,
          limit: 6,
        }),
      ]);
      setCtxCompare({ a: resA.data, b: resB.data });
    } finally {
      setExpBusy(false);
    }
  };

  const enhList = simResult?.enhancedRecommendations || [];
  const tradList = simResult?.traditionalRecommendations || [];
  const selectedRec = enhList.find((r) => r.canonicalProductId === selectedSku) || enhList[0] || null;
  const bd = selectedRec?.adminBreakdown;
  const rd = selectedRec?.ruleDetails;

  const waterfallItems = COMP_LIST.map((c) => ({
    label: c.label,
    raw: bd?.componentScores?.[c.key] ?? 0,
    weight: bd?.effectiveWeights?.[c.key] ?? 0,
    weighted: bd?.componentContributions?.[c.key] ?? 0,
    color: c.color,
  }));

  const radarAxes = COMP_LIST.map((c) => ({
    label: c.short,
    value: bd?.componentScores?.[c.key] ?? 0,
  }));

  const formatRawInput = (key) => {
    const details = bd?.componentDetails?.[key];
    if (key === 'association_strength' && rd) {
      return `Supp ${(rd.support * 100).toFixed(2)}% | Conf ${(rd.confidence * 100).toFixed(1)}% | Lift ${rd.lift.toFixed(2)}x`;
    }
    if (key === 'customer_relevance') {
      const tier = details?.history_tier || simResult?.customerSummary?.historyTier || 'NO_HISTORY';
      const orders = details?.total_orders ?? simResult?.customerSummary?.totalOrders ?? 0;
      return `Tier: ${tier} (${orders} orders)`;
    }
    if (key === 'profitability') {
      if (bd?.componentScores?.profitability == null) return details?.reason || 'UNAVAILABLE (no cost price)';
      return details?.estimated_gross_margin_ratio != null
        ? `Margin ${(details.estimated_gross_margin_ratio * 100).toFixed(1)}%`
        : 'Source margin available';
    }
    if (key === 'stability') {
      return details?.stability_tier ? `${details.stability_tier}` : bd?.componentScores?.stability != null ? 'Window-verified' : 'UNAVAILABLE';
    }
    if (key === 'novelty') {
      return details?.customer_unfamiliarity != null
        ? `Unfamiliarity ${(details.customer_unfamiliarity * 100).toFixed(0)}%`
        : 'Global self-info (-log2 p)';
    }
    if (key === 'temporal_relevance') {
      return contextKey ? `Context: ${contextKey}` : 'No context selected';
    }
    return '—';
  };

  return (
    <div className="space-y-6">
      <ProvenanceBanner
        datasetId={datasetId}
        isSynthetic={datasetId === 'basketiq_synthetic'}
        extraNote="Explainable BVS Laboratory: runs live against training artifacts without mutating frozen Phase 6 or Phase 9 results. Default formula: BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T. Session weights are illustrative and not claimed to be scientifically optimized."
      />

      {/* Interactive Controls Grid */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-extrabold text-[#10271F] flex items-center gap-2">
              <Sliders className="w-4 h-4 text-[#1B4D3E]" /> Interactive 6-Component BVS Simulator
            </h2>
            <p className="text-[11px] font-mono text-[#525E57] mt-0.5">
              {ctxOptions?.defaultFormula || 'BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T'}
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => {
                setProfile('balanced');
                setWeights(DEFAULT_WEIGHTS.balanced);
              }}
              className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] text-[11px] font-bold inline-flex items-center gap-1"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset Default
            </button>
            <button
              type="button"
              onClick={() => onExport('bvs_comparison_csv')}
              className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] text-[11px] font-bold inline-flex items-center gap-1"
            >
              <Download className="w-3.5 h-3.5" /> Export BVS CSV
            </button>
            <button
              type="button"
              onClick={runSimulation}
              disabled={loading || rawWeightSum <= 0}
              className="px-4 py-1.5 rounded-lg bg-[#10271F] text-[#A3E635] text-xs font-extrabold hover:bg-[#1B4D3E] disabled:opacity-50"
            >
              {loading ? 'Simulating...' : 'Run BVS Simulation'}
            </button>
          </div>
        </div>

        {/* Basket, Customer, Context, Preset & Limit Inputs */}
        <div className="grid grid-cols-1 md:grid-cols-12 gap-3 text-xs">
          <div className="md:col-span-4">
            <label className="font-bold text-[#525E57] block mb-1">Active Basket SKUs (comma-separated)</label>
            <input
              type="text"
              value={basketText}
              onChange={(e) => setBasketText(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] font-mono"
            />
            {(SAMPLE_BASKETS_BY_DS[datasetId] || []).length > 0 && (
              <div className="flex flex-wrap gap-1.5 mt-1.5">
                {SAMPLE_BASKETS_BY_DS[datasetId].map((sb) => (
                  <button
                    key={sb.skus}
                    type="button"
                    onClick={() => setBasketText(sb.skus)}
                    className="text-[10px] px-2 py-0.5 rounded bg-[#F4F2EA] hover:bg-[#E5E7E3] font-semibold text-[#10271F]"
                  >
                    {sb.label}
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="md:col-span-3">
            <label className="font-bold text-[#525E57] block mb-1">Anonymized Customer Profile</label>
            <select
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5]"
            >
              {(ctxOptions?.customerProfiles || [{ customerId: '', label: 'Anonymous / Cold-Start (NO_HISTORY)' }]).map((cp) => (
                <option key={cp.customerId || 'anon'} value={cp.customerId}>
                  {cp.label}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="font-bold text-[#525E57] block mb-1">
              Time Context ({datasetId === 'uci_online_retail_ii' ? 'UK Time' : 'IST'})
            </label>
            <select
              value={contextKey}
              disabled={datasetId === 'legacy_instacart'}
              onChange={(e) => setContextKey(e.target.value)}
              className="w-full px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] disabled:opacity-50"
            >
              <option value="">Omit Context (T inactive)</option>
              {(ctxOptions?.supportedContexts || ['period:MORNING', 'period:AFTERNOON', 'period:EVENING', 'period:NIGHT']).map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <label className="font-bold text-[#525E57] block mb-1">Strategy Preset</label>
            <select
              value={profile}
              onChange={(e) => {
                const p = e.target.value;
                setProfile(p);
                if (DEFAULT_WEIGHTS[p]) setWeights(DEFAULT_WEIGHTS[p]);
              }}
              className="w-full px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] font-bold"
            >
              <option value="balanced">Balanced (Default)</option>
              <option value="relevance_oriented">Relevance (R=0.40)</option>
              <option value="business_oriented">Business Margin (P=0.25)</option>
              <option value="discovery_oriented">Discovery Novelty (N=0.20)</option>
            </select>
          </div>

          <div className="md:col-span-1">
            <label className="font-bold text-[#525E57] block mb-1">Top-K</label>
            <select
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="w-full px-2 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] font-bold"
            >
              {[4, 6, 8, 10, 12].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
        </div>

        {rawWeightSum <= 0 && (
          <div className="bg-red-50 border border-red-200 text-red-800 rounded-xl px-3 py-2 text-xs flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 shrink-0" />
            <span>Total weight must be greater than zero. Adjust at least one slider or click Reset Default.</span>
          </div>
        )}

        {/* 6 Live Sliders */}
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 pt-2 border-t border-[#E5E7E3]">
          {COMP_LIST.map((c) => (
            <label key={c.key} className="bg-[#FAFAF5] rounded-xl p-3 border border-[#E5E7E3] text-[11px] space-y-1.5">
              <div className="flex justify-between font-bold text-[#10271F]">
                <span>{c.short}</span>
                <span className="tabular-nums">norm {normalizedWeights[c.key].toFixed(2)}</span>
              </div>
              <input
                type="range"
                min="0"
                max="0.6"
                step="0.05"
                value={weights[c.key]}
                onChange={(e) => setWeights((prev) => ({ ...prev, [c.key]: Math.max(0, Number(e.target.value)) }))}
                className="w-full"
              />
              <span className="text-[10px] text-[#525E57] block truncate">{c.label}</span>
            </label>
          ))}
        </div>
      </div>

      {/* Side-by-Side Comparison + Waterfall/Radar */}
      {simResult && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
          <div className="lg:col-span-4 bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2.5">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#525E57]">
              Traditional FP-Growth Top-{tradList.length}
            </h3>
            {tradList.length === 0 ? (
              <p className="text-xs text-[#525E57] py-4">No traditional matching rules for this basket.</p>
            ) : (
              tradList.map((r, i) => (
                <div key={r.canonicalProductId} className="p-3 rounded-xl border border-[#E5E7E3] bg-[#FAFAF5] text-xs">
                  <div className="font-bold text-[#10271F]">
                    #{i + 1} · {r.productName}
                  </div>
                  <div className="text-[10px] text-[#525E57] mt-1 tabular-nums">
                    Conf {(Number(r.confidence) * 100).toFixed(1)}% · Lift {Number(r.lift).toFixed(2)}× · Supp {(Number(r.support) * 100).toFixed(2)}%
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="lg:col-span-4 bg-white rounded-2xl border border-[#1B4D3E]/30 p-4 space-y-2.5">
            <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#10271F]">
              Enhanced BVS Top-{enhList.length} (Click to Inspect)
            </h3>
            {enhList.length === 0 ? (
              <p className="text-xs text-[#525E57] py-4">No enhanced candidates matched.</p>
            ) : (
              enhList.map((r) => {
                const delta = (r.traditionalRank || r.enhancedRank) - r.enhancedRank;
                const sel = selectedRec?.canonicalProductId === r.canonicalProductId;
                return (
                  <button
                    key={r.canonicalProductId}
                    type="button"
                    onClick={() => setSelectedSku(r.canonicalProductId)}
                    className={`w-full text-left p-2.5 rounded-xl border text-xs transition-all flex items-center gap-2.5 ${
                      sel ? 'bg-[#10271F] text-white border-[#10271F]' : 'bg-[#FAFAF5] border-[#E5E7E3] hover:bg-[#F4F2EA]'
                    }`}
                  >
                    {r.imageUrl ? (
                      <img src={r.imageUrl} alt={r.productName} className="w-9 h-9 rounded-lg object-cover bg-white shrink-0 border border-[#E5E7E3]" />
                    ) : (
                      <div className="w-9 h-9 rounded-lg bg-[#E6F4EA] text-[#10271F] flex items-center justify-center shrink-0">
                        <Package className="w-4 h-4" />
                      </div>
                    )}
                    <div className="min-w-0 flex-1">
                      <div className="flex justify-between items-center gap-2">
                        <span className="font-bold truncate">
                          #{r.enhancedRank} · {r.productName}
                        </span>
                        <span className={`font-extrabold shrink-0 ${sel ? 'text-[#A3E635]' : 'text-[#10271F]'}`}>
                          BVS {r.businessValueScore100}
                        </span>
                      </div>
                      <div className={`flex justify-between text-[10px] mt-0.5 ${sel ? 'text-gray-300' : 'text-[#525E57]'}`}>
                        <span>Trad #{r.traditionalRank} · Coverage {(r.evidenceCoverage * 100).toFixed(0)}%</span>
                        <span className="font-extrabold inline-flex items-center">
                          {delta > 0 ? (
                            <><ArrowUpRight className="w-3 h-3 text-emerald-400" /> +{delta}</>
                          ) : delta < 0 ? (
                            <><ArrowDownRight className="w-3 h-3 text-amber-400" /> {delta}</>
                          ) : (
                            <><Minus className="w-3 h-3" /> 0</>
                          )}
                        </span>
                      </div>
                    </div>
                  </button>
                );
              })
            )}
          </div>

          <div className="lg:col-span-4 bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-4">
            <div className="flex items-center justify-between border-b border-[#E5E7E3] pb-2">
              <div className="min-w-0">
                <h3 className="text-xs font-extrabold uppercase tracking-wider text-[#10271F]">6-Signal Decomposition</h3>
                <p className="text-[11px] text-[#525E57] truncate">{selectedRec?.productName || '—'}</p>
              </div>
              {bd && (
                <span className="px-2.5 py-1 rounded-lg bg-[#10271F] text-[#A3E635] text-xs font-extrabold shrink-0">
                  {bd.bvs100}/100
                </span>
              )}
            </div>
            {bd ? (
              <>
                <RadarPolygon axes={radarAxes} size={200} />
                <ContributionWaterfall items={waterfallItems} />
              </>
            ) : (
              <p className="text-xs text-[#525E57] py-8 text-center">Select an Enhanced item to audit contributions.</p>
            )}
          </div>
        </div>
      )}

      {/* Phase 14.3 Sub-Experiments & Mathematical Transparency */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-4">
        <div className="flex flex-wrap gap-2 border-b border-[#E5E7E3] pb-3">
          {[
            { id: 'audit', label: 'Mathematical Audit & Rule Inspector', icon: Calculator },
            { id: 'personalization', label: 'Personalization Comparison (2 Profiles)', icon: Users },
            { id: 'time_stability', label: 'Time Context & Stability Experiments', icon: Clock },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setExpTab(t.id)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold inline-flex items-center gap-1.5 ${
                  expTab === t.id ? 'bg-[#10271F] text-[#A3E635]' : 'bg-[#FAFAF5] text-[#18201B] hover:bg-[#F0F2EE]'
                }`}
              >
                <Icon className="w-3.5 h-3.5" /> {t.label}
              </button>
            );
          })}
        </div>

        {/* SUB-TAB 1: MATHEMATICAL AUDIT & RULE INSPECTOR */}
        {expTab === 'audit' && bd && (
          <div className="space-y-4">
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[#E5E7E3] text-[#525E57]">
                    <th className="py-2 pr-3">Component</th>
                    <th className="py-2 pr-3">Raw Inputs</th>
                    <th className="py-2 pr-3">Normalized [0,1]</th>
                    <th className="py-2 pr-3">Configured Wt</th>
                    <th className="py-2 pr-3">Effective Wt</th>
                    <th className="py-2 pr-3">Contribution</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F0F2EE]">
                  {COMP_LIST.map((c) => {
                    const score = bd.componentScores?.[c.key];
                    const cfgW = bd.configuredWeights?.[c.key] ?? normalizedWeights[c.key];
                    const effW = bd.effectiveWeights?.[c.key] ?? 0;
                    const contrib = bd.componentContributions?.[c.key];
                    return (
                      <tr key={c.key}>
                        <td className="py-2 pr-3 font-bold text-[#10271F]">{c.label}</td>
                        <td className="py-2 pr-3 text-[#525E57] text-[11px]">{formatRawInput(c.key)}</td>
                        <td className="py-2 pr-3 font-mono">
                          {score != null ? (
                            score.toFixed(4)
                          ) : (
                            <span className="px-2 py-0.5 rounded bg-amber-50 text-amber-800 text-[10px] font-bold">UNAVAILABLE</span>
                          )}
                        </td>
                        <td className="py-2 pr-3 font-mono">{Number(cfgW).toFixed(4)}</td>
                        <td className="py-2 pr-3 font-mono">{Number(effW).toFixed(4)}</td>
                        <td className="py-2 pr-3 font-mono font-bold text-[#15803D]">
                          {contrib != null ? Number(contrib).toFixed(4) : '—'}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>

            {rd && (
              <div className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-4 space-y-2 text-xs">
                <div className="font-extrabold text-[#10271F] flex items-center gap-1.5">
                  <GitMerge className="w-4 h-4 text-[#15803D]" /> Association Rule Inspector ({rd.ruleId})
                </div>
                <div className="font-semibold text-[#10271F]">
                  {rd.antecedentNames.join(' + ')} &rarr; {rd.consequentNames.join(' + ')}
                </div>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-2 font-mono text-[11px] text-[#525E57]">
                  <div className="bg-white p-2.5 rounded-lg border border-[#E5E7E3]">
                    <strong>Support</strong> = count(A&cup;B) / N = {rd.combinedCount} / {rd.totalTransactions} = <strong>{(rd.support * 100).toFixed(2)}%</strong>
                  </div>
                  <div className="bg-white p-2.5 rounded-lg border border-[#E5E7E3]">
                    <strong>Confidence</strong> = count(A&cup;B) / count(A) = {rd.combinedCount} / {rd.antecedentCount} = <strong>{(rd.confidence * 100).toFixed(1)}%</strong>
                  </div>
                  <div className="bg-white p-2.5 rounded-lg border border-[#E5E7E3]">
                    <strong>Lift</strong> = Conf / Supp(B) = <strong>{rd.lift.toFixed(3)}x</strong>
                  </div>
                </div>
              </div>
            )}

            <button
              type="button"
              onClick={() => setShowMathGuide((v) => !v)}
              className="text-xs font-bold text-[#10271F] inline-flex items-center gap-1 hover:underline"
            >
              {showMathGuide ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
              {showMathGuide ? 'Hide' : 'Show'} Normalization, Clipping &amp; Renormalization Logic
            </button>
            {showMathGuide && (
              <div className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-4 text-[11px] text-[#525E57] space-y-1.5">
                <p><strong>Association Strength (A):</strong> Combines log-min-max normalized support, clipped confidence [0,1], and p95-capped positive log-lift (lift &le; 1 maps to 0.0).</p>
                <p><strong>Customer Relevance (R):</strong> Uses Bayesian shrinkage n/(n+k) for limited-history users; NO_HISTORY / anonymous users are marked UNAVAILABLE (never zero-penalized).</p>
                <p><strong>Profitability (P):</strong> Log-min-max unit profit + min-max gross margin ratio. Missing cost prices mark P as UNAVAILABLE (never 0.00).</p>
                <p><strong>Stability (S) &amp; Novelty (N) &amp; Temporal (T):</strong> Cross-window CV stability (S), Laplace-smoothed self-information -log2(p) + customer unfamiliarity (N), and bounded r/(r+1) temporal affinity ratio (T). Missing components trigger proportional renormalization: w_eff[i] = w_cfg[i] / &Sigma; w_cfg[available].</p>
              </div>
            )}
          </div>
        )}

        {/* SUB-TAB 2: PERSONALIZATION COMPARISON */}
        {expTab === 'personalization' && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-end gap-3 text-xs">
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Profile A</label>
                <select value={custA} onChange={(e) => setCustA(e.target.value)} className="border border-[#D4DDD7] rounded-lg px-2.5 py-1.5 bg-white">
                  {(ctxOptions?.customerProfiles || []).map((cp) => (
                    <option key={`a-${cp.customerId}`} value={cp.customerId}>{cp.label}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Profile B</label>
                <select value={custB} onChange={(e) => setCustB(e.target.value)} className="border border-[#D4DDD7] rounded-lg px-2.5 py-1.5 bg-white">
                  {(ctxOptions?.customerProfiles || []).map((cp) => (
                    <option key={`b-${cp.customerId}`} value={cp.customerId}>{cp.label}</option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                disabled={expBusy}
                onClick={runCustomerComparison}
                className="px-4 py-1.5 rounded-xl bg-[#10271F] text-[#A3E635] font-bold disabled:opacity-50"
              >
                {expBusy ? 'Comparing...' : 'Compare Customer Profiles'}
              </button>
            </div>
            {custCompare && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                {[
                  { title: 'Profile A', data: custCompare.a },
                  { title: 'Profile B', data: custCompare.b },
                ].map((side) => (
                  <div key={side.title} className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-3 space-y-2">
                    <div className="font-extrabold text-[#10271F]">
                      {side.title}: {side.data?.customerSummary ? `${side.data.customerSummary.historyTier} (${side.data.customerSummary.totalOrders} orders)` : 'Anonymous / NO_HISTORY'}
                    </div>
                    {(side.data?.enhancedRecommendations || []).map((r) => (
                      <div key={r.canonicalProductId} className="bg-white p-2 rounded-lg border border-[#E5E7E3] flex justify-between">
                        <span>#{r.enhancedRank} {r.productName}</span>
                        <strong className="font-mono">BVS {r.businessValueScore100} (R:{r.adminBreakdown?.componentScores?.customer_relevance?.toFixed(2) ?? 'N/A'})</strong>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* SUB-TAB 3: TIME CONTEXT & STABILITY EXPERIMENTS */}
        {expTab === 'time_stability' && (
          <div className="space-y-4 text-xs">
            <div className="flex flex-wrap items-end gap-3">
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Context A</label>
                <select value={ctxA} onChange={(e) => setCtxA(e.target.value)} className="border border-[#D4DDD7] rounded-lg px-2.5 py-1.5 bg-white">
                  {(ctxOptions?.supportedContexts || ['period:MORNING', 'period:EVENING']).map((c) => (
                    <option key={`ca-${c}`} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-[11px] font-bold text-[#525E57] mb-1">Context B</label>
                <select value={ctxB} onChange={(e) => setCtxB(e.target.value)} className="border border-[#D4DDD7] rounded-lg px-2.5 py-1.5 bg-white">
                  {(ctxOptions?.supportedContexts || ['period:MORNING', 'period:EVENING']).map((c) => (
                    <option key={`cb-${c}`} value={c}>{c}</option>
                  ))}
                </select>
              </div>
              <button
                type="button"
                disabled={expBusy || datasetId === 'legacy_instacart'}
                onClick={runContextComparison}
                className="px-4 py-1.5 rounded-xl bg-[#10271F] text-[#A3E635] font-bold disabled:opacity-50"
              >
                {expBusy ? 'Comparing...' : 'Compare Time Contexts'}
              </button>
            </div>

            {ctxCompare && (
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {[
                  { label: ctxA, data: ctxCompare.a },
                  { label: ctxB, data: ctxCompare.b },
                ].map((side) => (
                  <div key={side.label} className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-3 space-y-2">
                    <div className="font-extrabold text-[#10271F]">{side.label}</div>
                    {(side.data?.enhancedRecommendations || []).map((r) => (
                      <div key={r.canonicalProductId} className="bg-white p-2 rounded-lg border border-[#E5E7E3] flex justify-between">
                        <span>#{r.enhancedRank} {r.productName}</span>
                        <strong className="font-mono">BVS {r.businessValueScore100} (T:{r.adminBreakdown?.componentScores?.temporal_relevance?.toFixed(2) ?? 'N/A'})</strong>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
            )}

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-3 space-y-1.5">
                <div className="font-extrabold text-[#15803D]">Most Stable Rules (Window-Level S)</div>
                {(ctxOptions?.stabilityHighlights?.stable || []).map((st) => (
                  <div key={st.rule_id} className="flex justify-between text-[11px]">
                    <span className="font-mono">{st.rule_id}</span>
                    <strong>S = {Number(st.score).toFixed(3)}{st.stability_tier ? ` (${st.stability_tier})` : ''}</strong>
                  </div>
                ))}
              </div>
              <div className="bg-[#FAFAF5] border border-[#E5E7E3] rounded-xl p-3 space-y-1.5">
                <div className="font-extrabold text-amber-800">Least Stable Rules (Window-Level S)</div>
                {(ctxOptions?.stabilityHighlights?.unstable || []).map((st) => (
                  <div key={st.rule_id} className="flex justify-between text-[11px]">
                    <span className="font-mono">{st.rule_id}</span>
                    <strong>S = {Number(st.score).toFixed(3)}{st.stability_tier ? ` (${st.stability_tier})` : ''}</strong>
                  </div>
                ))}
              </div>
            </div>

            <p className="text-[11px] text-[#525E57] italic">
              Scientific Caveat: Association rules, temporal ratios, and BVS rankings reflect historical co-occurrence evidence in observed transactions — not causal purchase predictions.
            </p>
          </div>
        )}
      </div>
    </div>
  );
};
