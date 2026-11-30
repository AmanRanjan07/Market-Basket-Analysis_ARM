import React, { useEffect, useMemo, useState } from 'react';
import { GitMerge, Network, Layers, Gauge, ZoomIn, ZoomOut, RotateCcw, Download } from 'lucide-react';
import { apiClient } from '../../api/client';
import { GroupedBarChart, LineTrendChart, ProvenanceBanner, ScatterPlot, StatCard } from './AnalyticsCharts';

const CATEGORY_COLORS = {
  'staples-grains': '#10271F',
  'cooking-oils-spices': '#B45309',
  'dairy-breakfast': '#0369A1',
  'snacks-biscuits': '#7C3AED',
  beverages: '#047857',
  'personal-care': '#BE185D',
  'household-essentials': '#475569',
  'fresh-fruits-vegetables': '#15803D',
  'bakery-breads': '#C2410C',
  'sauces-condiments': '#0F766E',
};

export const AssociationMiningTab = ({
  datasetId,
  onExport,
  initialSubTab = 'rules',
  initialAlgorithm = 'fp_growth',
}) => {
  const [subTab, setSubTab] = useState(initialSubTab);
  const [algorithm, setAlgorithm] = useState(initialAlgorithm);

  useEffect(() => {
    if (initialSubTab) setSubTab(initialSubTab);
  }, [initialSubTab]);

  useEffect(() => {
    if (initialAlgorithm) setAlgorithm(initialAlgorithm);
  }, [initialAlgorithm]);

  // Rule Explorer state
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('ALL');
  const [minConfidence, setMinConfidence] = useState(0.2);
  const [minLift, setMinLift] = useState(1.0);
  const [sortBy, setSortBy] = useState('lift');
  const [page, setPage] = useState(1);
  const [rulesData, setRulesData] = useState(null);
  const [selectedRule, setSelectedRule] = useState(null);

  // Network state
  const [netData, setNetData] = useState(null);
  const [netZoom, setNetZoom] = useState(1);
  const [selectedNodeId, setSelectedNodeId] = useState(null);
  const [netMinConf, setNetMinConf] = useState(0.22);
  const [netMinLift, setNetMinLift] = useState(1.4);

  // Itemsets & Benchmark state
  const [itemData, setItemData] = useState(null);
  const [itemLen, setItemLen] = useState('');

  useEffect(() => {
    setPage(1);
    setSelectedRule(null);
    setSelectedNodeId(null);
    setCategory('ALL');
  }, [datasetId, algorithm]);

  useEffect(() => {
    if (subTab !== 'rules') return;
    let active = true;
    apiClient
      .get('/admin/analytics/rules', {
        params: { datasetId, algorithm, search, category, minConfidence, minLift, sortBy, page, pageSize: 15 },
      })
      .then((res) => active && setRulesData(res.data))
      .catch(() => active && setRulesData({ available: false }));
    return () => {
      active = false;
    };
  }, [subTab, datasetId, algorithm, search, category, minConfidence, minLift, sortBy, page]);

  useEffect(() => {
    if (subTab !== 'network') return;
    let active = true;
    apiClient
      .get('/admin/analytics/network', {
        params: { datasetId, algorithm, productFilter: search, category, minConfidence: netMinConf, minLift: netMinLift, maxEdges: 32 },
      })
      .then((res) => active && setNetData(res.data))
      .catch(() => active && setNetData({ available: false }));
    return () => {
      active = false;
    };
  }, [subTab, datasetId, algorithm, search, category, netMinConf, netMinLift]);

  useEffect(() => {
    if (subTab !== 'itemsets' && subTab !== 'benchmarks') return;
    let active = true;
    apiClient
      .get('/admin/analytics/itemsets', {
        params: { datasetId, algorithm, ...(itemLen ? { length: Number(itemLen) } : {}), search, limit: 60 },
      })
      .then((res) => active && setItemData(res.data))
      .catch(() => active && setItemData({ available: false }));
    return () => {
      active = false;
    };
  }, [subTab, datasetId, algorithm, itemLen, search]);

  // Deterministic circular/ring layout preserving hyperedge conjunction nodes
  const graphLayout = useMemo(() => {
    if (!netData?.nodes?.length) return { nodes: [], edges: [] };
    const prodNodes = netData.nodes.filter((n) => n.kind === 'product');
    const ruleNodes = netData.nodes.filter((n) => n.kind === 'rule_conjunction');
    const pos = {};
    const cx = 360;
    const cy = 230;
    const outerR = Math.min(185, 110 + prodNodes.length * 2.5);
    prodNodes.forEach((n, idx) => {
      const a = -Math.PI / 2 + (idx / Math.max(1, prodNodes.length)) * 2 * Math.PI;
      pos[n.id] = { x: cx + outerR * Math.cos(a), y: cy + outerR * Math.sin(a), ...n };
    });
    const innerR = 78;
    ruleNodes.forEach((n, idx) => {
      const a = -Math.PI / 2 + (idx / Math.max(1, ruleNodes.length)) * 2 * Math.PI;
      pos[n.id] = { x: cx + innerR * Math.cos(a), y: cy + innerR * Math.sin(a), ...n };
    });
    return { nodes: Object.values(pos), pos, edges: netData.edges || [] };
  }, [netData]);

  const bench = itemData?.benchmark;
  const threshRows = itemData?.thresholdSensitivity?.results || [];

  return (
    <div className="space-y-5">
      <ProvenanceBanner datasetId={datasetId} isSynthetic={true} />

      {/* Sub-navigation + Shared Algorithm Switch */}
      <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {[
            { id: 'rules', label: 'Rule Explorer', icon: GitMerge },
            { id: 'network', label: 'Association Network Graph', icon: Network },
            { id: 'itemsets', label: 'Frequent Itemsets', icon: Layers },
            { id: 'benchmarks', label: 'FP-Growth vs ECLAT & Sensitivity', icon: Gauge },
          ].map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setSubTab(t.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-bold inline-flex items-center gap-1.5 transition-colors ${
                  subTab === t.id
                    ? 'bg-[#10271F] text-[#A3E635]'
                    : 'bg-[#FAFAF5] text-[#18201B] hover:bg-[#F4F2EA] border border-[#E5E7E3]'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {t.label}
              </button>
            );
          })}
        </div>

        <div className="flex items-center gap-2 text-xs">
          <span className="font-bold text-[#525E57]">Algorithm:</span>
          <select
            aria-label="Mining algorithm selector"
            value={algorithm}
            onChange={(e) => setAlgorithm(e.target.value)}
            className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] font-bold text-[#10271F]"
          >
            <option value="fp_growth">FP-Growth (Prefix Tree)</option>
            <option value="eclat">ECLAT (Vertical TID-Set)</option>
          </select>
          <button
            type="button"
            onClick={() => onExport(subTab === 'itemsets' ? 'itemsets_csv' : 'rules_csv')}
            className="px-2.5 py-1.5 rounded-lg border border-[#D8DDD5] hover:bg-[#F4F2EA] font-bold text-[#10271F] inline-flex items-center gap-1"
          >
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
        </div>
      </div>

      {/* RULE EXPLORER */}
      {subTab === 'rules' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
              placeholder="Search product / SKU..."
              className="px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5]"
            />
            {datasetId === 'uci_online_retail_ii' ? (
              <div className="px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] text-[#525E57] flex items-center">
                Categories: Uncategorized (No Fake Mapping)
              </div>
            ) : (
              <select
                value={category}
                onChange={(e) => {
                  setCategory(e.target.value);
                  setPage(1);
                }}
                className="px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5]"
              >
                <option value="ALL">All Categories</option>
                <option value="staples-grains">Staples &amp; Grains</option>
                <option value="cooking-oils-spices">Oils &amp; Spices</option>
                <option value="dairy-breakfast">Dairy &amp; Breakfast</option>
                <option value="snacks-biscuits">Snacks &amp; Biscuits</option>
                <option value="beverages">Beverages</option>
                <option value="household-essentials">Household Essentials</option>
                <option value="fresh-fruits-vegetables">Fresh Produce</option>
              </select>
            )}
            <label className="flex flex-col gap-1 font-semibold text-[#525E57]">
              Min Confidence: {minConfidence.toFixed(2)}
              <input
                type="range"
                min="0"
                max="0.7"
                step="0.05"
                value={minConfidence}
                onChange={(e) => {
                  setMinConfidence(Number(e.target.value));
                  setPage(1);
                }}
              />
            </label>
            <label className="flex flex-col gap-1 font-semibold text-[#525E57]">
              Min Lift: {minLift.toFixed(1)}
              <input
                type="range"
                min="1"
                max="5"
                step="0.1"
                value={minLift}
                onChange={(e) => {
                  setMinLift(Number(e.target.value));
                  setPage(1);
                }}
              />
            </label>
            <select
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value)}
              className="px-3 py-2 rounded-lg border border-[#D8DDD5] bg-[#FAFAF5] font-semibold"
            >
              <option value="lift">Sort: Highest Lift</option>
              <option value="confidence">Sort: Confidence</option>
              <option value="support">Sort: Support</option>
              <option value="leverage">Sort: Leverage</option>
              <option value="joint_count">Sort: Joint Count</option>
            </select>
          </div>

          <div className="bg-white rounded-2xl border border-[#E5E7E3] overflow-hidden">
            <div className="px-4 py-3 bg-[#FAFAF5] border-b border-[#E5E7E3] flex items-center justify-between text-xs">
              <span className="font-bold text-[#10271F]">
                Showing {rulesData?.items?.length ?? 0} of {rulesData?.total ?? 0} mined rules ({algorithm})
              </span>
              <span className="text-[#525E57]">Click any rule row for mathematical formula drilldown</span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-[#F4F2EA] text-[10px] font-extrabold uppercase tracking-wider text-[#525E57]">
                    <th className="p-3">Antecedent (If Basket Contains)</th>
                    <th className="p-3">Consequent (Recommended)</th>
                    <th className="p-3 text-right">Support</th>
                    <th className="p-3 text-right">Confidence</th>
                    <th className="p-3 text-right">Lift</th>
                    <th className="p-3 text-right">Leverage</th>
                    <th className="p-3 text-right">Joint Orders</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7E3]">
                  {(rulesData?.items || []).map((r) => (
                    <tr
                      key={r.rule_id}
                      onClick={() => setSelectedRule(r)}
                      className={`cursor-pointer transition-colors ${
                        selectedRule?.rule_id === r.rule_id ? 'bg-[#A3E635]/20' : 'hover:bg-[#FAFAF5]'
                      }`}
                    >
                      <td className="p-3 font-semibold text-[#10271F]">{(r.antecedent_names || []).join(' + ')}</td>
                      <td className="p-3 font-semibold text-[#1B4D3E]">{(r.consequent_names || []).join(' + ')}</td>
                      <td className="p-3 text-right tabular-nums">{Number(r.support).toFixed(4)}</td>
                      <td className="p-3 text-right tabular-nums font-bold">{(Number(r.confidence) * 100).toFixed(1)}%</td>
                      <td className="p-3 text-right tabular-nums font-extrabold text-[#10271F]">{Number(r.lift).toFixed(2)}×</td>
                      <td className="p-3 text-right tabular-nums">{Number(r.leverage).toFixed(4)}</td>
                      <td className="p-3 text-right tabular-nums">{r.combined_support_count}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <div className="px-4 py-3 border-t border-[#E5E7E3] flex items-center justify-between text-xs">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="px-3 py-1 rounded-lg border border-[#D8DDD5] disabled:opacity-40 font-semibold"
              >
                Previous
              </button>
              <span className="font-semibold text-[#525E57]">
                Page {page} of {rulesData?.totalPages ?? 1}
              </span>
              <button
                type="button"
                disabled={page >= (rulesData?.totalPages ?? 1)}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1 rounded-lg border border-[#D8DDD5] disabled:opacity-40 font-semibold"
              >
                Next
              </button>
            </div>
          </div>

          {selectedRule && (
            <div className="rounded-2xl border border-[#1B4D3E] bg-[#10271F] text-[#FAFAF5] p-4 text-xs space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-extrabold text-[#A3E635]">Rule Mathematical Derivation — {selectedRule.rule_id}</span>
                <span className="text-[11px] text-gray-300">Trained on N = {selectedRule.total_transactions} training transactions</span>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-3 gap-3 pt-1">
                <div className="bg-white/10 rounded-xl p-3">
                  <div className="text-[10px] text-gray-300 uppercase">Support &amp; Confidence</div>
                  <div className="mt-1 font-mono text-[11px]">
                    P(A∪B) = {selectedRule.combined_support_count}/{selectedRule.total_transactions} ={' '}
                    {Number(selectedRule.support).toFixed(4)}
                  </div>
                  <div className="font-mono text-[11px]">
                    P(B|A) = {selectedRule.combined_support_count}/{selectedRule.antecedent_support_count} ={' '}
                    {Number(selectedRule.confidence).toFixed(4)}
                  </div>
                </div>
                <div className="bg-white/10 rounded-xl p-3">
                  <div className="text-[10px] text-gray-300 uppercase">Lift &amp; Independence</div>
                  <div className="mt-1 font-mono text-[11px]">
                    P(B) = {selectedRule.consequent_support_count}/{selectedRule.total_transactions} ={' '}
                    {Number(selectedRule.consequent_support).toFixed(4)}
                  </div>
                  <div className="font-mono text-[11px]">
                    Lift = Conf(A→B)/P(B) = <strong>{Number(selectedRule.lift).toFixed(3)}×</strong>
                  </div>
                </div>
                <div className="bg-white/10 rounded-xl p-3">
                  <div className="text-[10px] text-gray-300 uppercase">Leverage &amp; Conviction</div>
                  <div className="mt-1 font-mono text-[11px]">Leverage = {Number(selectedRule.leverage).toFixed(5)}</div>
                  <div className="font-mono text-[11px]">
                    Conviction = {selectedRule.conviction_is_infinite ? '∞' : Number(selectedRule.conviction ?? 0).toFixed(3)}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Phase 14.5: Support-Confidence-Lift Visualization & Cross-Selling Opportunities */}
          {(rulesData?.items || []).length > 0 && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2">
                <h3 className="text-sm font-extrabold text-[#10271F]">Support–Confidence–Lift Distribution</h3>
                <p className="text-[11px] text-[#525E57]">
                  Each point is an association rule (lime points indicate strong cross-sell Lift &ge; 2.0&times;).
                </p>
                <ScatterPlot
                  points={(rulesData?.items || []).map((r) => ({
                    x: Number((Number(r.support) * 100).toFixed(2)),
                    y: Number((Number(r.confidence) * 100).toFixed(1)),
                    label: `${(r.antecedent_names || r.antecedent).join(' + ')} → ${(r.consequent_names || r.consequent).join(' + ')} (Lift ${Number(r.lift).toFixed(2)}x)`,
                    highlight: Number(r.lift) >= 2.0,
                    color: Number(r.lift) >= 2.0 ? '#A3E635' : '#10271F',
                  }))}
                  xLabel="Support (%)"
                  yLabel="Confidence (%)"
                  height={230}
                />
              </div>

              <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2.5">
                <h3 className="text-sm font-extrabold text-[#10271F]">Actionable Cross-Selling Opportunities</h3>
                <p className="text-[11px] text-[#525E57]">
                  Highest-lift pairings from the active rule set — click any pairing to inspect exact transaction counts.
                </p>
                <div className="space-y-2">
                  {[...(rulesData?.items || [])]
                    .sort((a, b) => Number(b.lift) - Number(a.lift))
                    .slice(0, 5)
                    .map((r) => (
                      <button
                        key={`cs-${r.rule_id}`}
                        type="button"
                        onClick={() => setSelectedRule(r)}
                        className="w-full text-left p-2.5 rounded-xl bg-[#FAFAF5] hover:bg-[#E6F4EA] border border-[#E5E7E3] text-xs flex items-center justify-between gap-2 transition-colors"
                      >
                        <div className="min-w-0">
                          <div className="font-bold text-[#10271F] truncate">
                            {(r.antecedent_names || r.antecedent).join(' + ')} &rarr; {(r.consequent_names || r.consequent).join(' + ')}
                          </div>
                          <div className="text-[10px] text-[#525E57] font-mono">
                            Supp {(Number(r.support) * 100).toFixed(2)}% · Conf {(Number(r.confidence) * 100).toFixed(1)}%
                          </div>
                        </div>
                        <span className="px-2 py-0.5 rounded-lg bg-[#10271F] text-[#A3E635] font-mono font-extrabold text-[11px] shrink-0">
                          {Number(r.lift).toFixed(2)}&times;
                        </span>
                      </button>
                    ))}
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* NETWORK GRAPH */}
      {subTab === 'network' && (
        <div className="space-y-4">
          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 flex flex-wrap items-center justify-between gap-3 text-xs">
            <div className="flex flex-wrap items-center gap-3">
              <label className="font-semibold text-[#525E57]">
                Min Confidence: {netMinConf.toFixed(2)}
                <input
                  type="range"
                  min="0.1"
                  max="0.6"
                  step="0.02"
                  value={netMinConf}
                  onChange={(e) => setNetMinConf(Number(e.target.value))}
                  className="ml-2 align-middle"
                />
              </label>
              <label className="font-semibold text-[#525E57]">
                Min Lift: {netMinLift.toFixed(1)}
                <input
                  type="range"
                  min="1.0"
                  max="4.0"
                  step="0.1"
                  value={netMinLift}
                  onChange={(e) => setNetMinLift(Number(e.target.value))}
                  className="ml-2 align-middle"
                />
              </label>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setNetZoom((z) => Math.min(1.6, z + 0.15))}
                className="p-1.5 rounded-lg border border-[#D8DDD5] hover:bg-[#F4F2EA]"
                aria-label="Zoom in graph"
              >
                <ZoomIn className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setNetZoom((z) => Math.max(0.7, z - 0.15))}
                className="p-1.5 rounded-lg border border-[#D8DDD5] hover:bg-[#F4F2EA]"
                aria-label="Zoom out graph"
              >
                <ZoomOut className="w-3.5 h-3.5" />
              </button>
              <button
                type="button"
                onClick={() => {
                  setNetZoom(1);
                  setSelectedNodeId(null);
                }}
                className="p-1.5 rounded-lg border border-[#D8DDD5] hover:bg-[#F4F2EA]"
                aria-label="Reset network view"
              >
                <RotateCcw className="w-3.5 h-3.5" />
              </button>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
              <span className="font-bold text-[#10271F]">
                Faithful Association Network ({netData?.displayedRuleCount ?? 0} of {netData?.totalFilteredRules ?? 0} matching rules)
              </span>
              <span className="text-[11px] text-[#525E57]">
                Circles = Product SKUs · Diamonds = Explicit Multi-Item Rule Conjunction Hyperedges
              </span>
            </div>

            <div className="border border-[#E5E7E3] rounded-xl bg-[#FAFAF5] overflow-auto">
              <svg
                viewBox="0 0 720 460"
                className="w-full h-[400px]"
                style={{ transform: `scale(${netZoom})`, transformOrigin: 'center center' }}
                role="img"
                aria-label="Association rule network graph"
              >
                <defs>
                  <marker id="bq-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse">
                    <path d="M 0 1 L 10 5 L 0 9 z" fill="#1B4D3E" />
                  </marker>
                </defs>
                {graphLayout.edges.map((e) => {
                  const s = graphLayout.pos?.[e.source];
                  const t = graphLayout.pos?.[e.target];
                  if (!s || !t) return null;
                  const dimmed = selectedNodeId && e.source !== selectedNodeId && e.target !== selectedNodeId;
                  return (
                    <line
                      key={e.id}
                      x1={s.x}
                      y1={s.y}
                      x2={t.x}
                      y2={t.y}
                      stroke={e.isHyperedge ? '#B45309' : '#1B4D3E'}
                      strokeWidth={Math.min(3.5, Math.max(1, Number(e.confidence) * 4))}
                      strokeDasharray={e.isHyperedge ? '4 2' : undefined}
                      opacity={dimmed ? 0.14 : 0.72}
                      markerEnd="url(#bq-arrow)"
                    >
                      <title>{`Lift ${Number(e.lift).toFixed(2)}× · Conf ${(Number(e.confidence) * 100).toFixed(1)}%`}</title>
                    </line>
                  );
                })}
                {graphLayout.nodes.map((n) => {
                  const isRuleNode = n.kind === 'rule_conjunction';
                  const isSel = selectedNodeId === n.id;
                  const fill = isRuleNode ? '#F59E0B' : CATEGORY_COLORS[n.categorySlug] || '#10271F';
                  return (
                    <g
                      key={n.id}
                      onClick={() => setSelectedNodeId(isSel ? null : n.id)}
                      className="cursor-pointer"
                    >
                      {isRuleNode ? (
                        <polygon
                          points={`${n.x},${n.y - 8} ${n.x + 8},${n.y} ${n.x},${n.y + 8} ${n.x - 8},${n.y}`}
                          fill="#F59E0B"
                          stroke="#10271F"
                          strokeWidth={isSel ? 2.5 : 1.2}
                        />
                      ) : (
                        <circle
                          cx={n.x}
                          cy={n.y}
                          r={Math.min(13, 6 + (n.degree || 1) * 0.8)}
                          fill={fill}
                          stroke={isSel ? '#A3E635' : '#FFFFFF'}
                          strokeWidth={isSel ? 3 : 1.5}
                        />
                      )}
                      <text x={n.x} y={n.y + (isRuleNode ? 16 : 19)} textAnchor="middle" fontSize="8.5" fontWeight="600" fill="#18201B">
                        {String(n.label).split('—')[0].trim().slice(0, 18)}
                      </text>
                      <title>{`${n.label} (${n.categoryName || 'Rule Conjunction'})`}</title>
                    </g>
                  );
                })}
              </svg>
            </div>
          </div>
        </div>
      )}

      {/* FREQUENT ITEMSETS */}
      {subTab === 'itemsets' && (
        <div className="space-y-4">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-2">
              <h3 className="text-xs font-extrabold text-[#10271F]">Itemset Count by Length</h3>
              <GroupedBarChart
                data={(itemData?.byLength || []).map((x) => ({ label: `k=${x.length}`, count: x.count }))}
                series={[{ key: 'count', label: 'Frequent Itemsets', color: '#1B4D3E' }]}
                height={190}
                valueFormatter={(v) => `${Math.round(v)}`}
              />
            </div>
            <div className="lg:col-span-2 bg-white rounded-2xl border border-[#E5E7E3] p-4 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex gap-1.5">
                  {['', '1', '2', '3'].map((k) => (
                    <button
                      key={k || 'all'}
                      type="button"
                      onClick={() => setItemLen(k)}
                      className={`px-2.5 py-1 rounded-lg font-bold border ${
                        itemLen === k ? 'bg-[#10271F] text-[#A3E635] border-[#10271F]' : 'bg-[#FAFAF5] border-[#E5E7E3]'
                      }`}
                    >
                      {k ? `${k}-Itemsets` : 'All Lengths'}
                    </button>
                  ))}
                </div>
                <span className="font-semibold text-[#525E57]">
                  Total: {itemData?.totalItemsets ?? 0} itemsets ({itemData?.filteredTotal ?? 0} shown)
                </span>
              </div>
              <div className="max-h-72 overflow-y-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead>
                    <tr className="bg-[#F4F2EA] text-[10px] font-extrabold uppercase text-[#525E57]">
                      <th className="p-2.5">Length</th>
                      <th className="p-2.5">Itemset Members</th>
                      <th className="p-2.5 text-right">Support</th>
                      <th className="p-2.5 text-right">Orders</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#E5E7E3]">
                    {(itemData?.items || []).map((it, i) => (
                      <tr key={i} className="hover:bg-[#FAFAF5]">
                        <td className="p-2.5 font-bold text-[#10271F]">{it.length}</td>
                        <td className="p-2.5">{(it.item_names || it.items || []).join(' + ')}</td>
                        <td className="p-2.5 text-right tabular-nums font-semibold">{Number(it.support).toFixed(4)}</td>
                        <td className="p-2.5 text-right tabular-nums">{it.support_count}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* FP-GROWTH vs ECLAT BENCHMARK LAB */}
      {subTab === 'benchmarks' && bench && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
            <StatCard
              label="FP-Growth Total Median"
              value={`${Number(bench.fp_growth?.total_duration_median_sec ?? 0).toFixed(4)} s`}
              sub={`Mining: ${Number(bench.fp_growth?.mining_duration_median_sec ?? 0).toFixed(4)} s`}
            />
            <StatCard
              label="ECLAT Total Median"
              value={`${Number(bench.eclat?.total_duration_median_sec ?? 0).toFixed(4)} s`}
              sub={`Mining: ${Number(bench.eclat?.mining_duration_median_sec ?? 0).toFixed(4)} s`}
              accent="lime"
            />
            <StatCard
              label="Peak Memory Delta"
              value={`${Number(bench.eclat?.peak_memory_kb ?? 0).toFixed(0)} KB`}
              sub={`FP-Growth: ${Number(bench.fp_growth?.peak_memory_kb ?? 0).toFixed(0)} KB`}
            />
            <StatCard
              label="Output Equivalence Parity"
              value={(bench.parity?.parity_passed ?? bench.parity?.exact_parity_passed) ? '100% Exact' : 'Mismatch'}
              sub={`${bench.fp_growth?.frequent_itemset_count} itemsets · ${bench.fp_growth?.association_rule_count} rules`}
              accent="emerald"
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 space-y-2">
              <h3 className="text-sm font-extrabold text-[#10271F]">Support Threshold Sensitivity (Confidence = 0.20)</h3>
              <LineTrendChart
                data={threshRows
                  .filter((r) => Math.abs(r.min_confidence - 0.2) < 1e-6)
                  .map((r) => ({
                    label: String(r.min_support),
                    rules: r.association_rule_count,
                    itemsets: r.frequent_itemset_count,
                  }))}
                series={[
                  { key: 'itemsets', label: 'Frequent Itemsets', color: '#10271F' },
                  { key: 'rules', label: 'Association Rules', color: '#1B4D3E' },
                ]}
                valueFormatter={(v) => `${Math.round(v)}`}
              />
            </div>

            <div className="bg-white rounded-2xl border border-[#E5E7E3] p-5 overflow-auto max-h-80">
              <h3 className="text-sm font-extrabold text-[#10271F] mb-2">Threshold Grid Inspection</h3>
              <table className="w-full text-left text-[11px] border-collapse">
                <thead>
                  <tr className="bg-[#F4F2EA] text-[10px] font-extrabold uppercase text-[#525E57]">
                    <th className="p-2">Min Supp</th>
                    <th className="p-2">Min Conf</th>
                    <th className="p-2 text-right">Itemsets</th>
                    <th className="p-2 text-right">Rules</th>
                    <th className="p-2 text-right">Tx Coverage</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E5E7E3]">
                  {threshRows.slice(0, 12).map((r, i) => (
                    <tr key={i}>
                      <td className="p-2 font-bold">{r.min_support}</td>
                      <td className="p-2">{r.min_confidence}</td>
                      <td className="p-2 text-right tabular-nums">{r.frequent_itemset_count}</td>
                      <td className="p-2 text-right tabular-nums font-bold">{r.association_rule_count}</td>
                      <td className="p-2 text-right tabular-nums">{((r.transaction_rule_coverage_ratio ?? 0) * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
