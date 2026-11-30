import React, { useState, useEffect, useCallback } from 'react';
import { GitBranch, Search, AlertCircle, Database } from 'lucide-react';
import { apiClient } from '../api/client';

export const AdminRuleInspector = () => {
  const [datasetId, setDatasetId] = useState('basketiq_synthetic');
  const [algorithm, setAlgorithm] = useState('fp_growth');
  const [sortBy, setSortBy] = useState('confidence');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);

  const [metadata, setMetadata] = useState(null);
  const [rulesData, setRulesData] = useState({ items: [], total: 0, page: 1, total_pages: 1 });
  const [available, setAvailable] = useState(true);
  const [loading, setLoading] = useState(true);

  const fetchMiningData = useCallback(async () => {
    setLoading(true);
    try {
      const [metaRes, rulesRes] = await Promise.all([
        apiClient.get(`/admin/mining/metadata?datasetId=${datasetId}&algorithm=${algorithm}`),
        apiClient.get(
          `/admin/mining/rules?datasetId=${datasetId}&algorithm=${algorithm}&sortBy=${sortBy}&page=${page}&pageSize=12${
            search.trim() ? `&search=${encodeURIComponent(search.trim())}` : ''
          }`
        ),
      ]);

      const metaBody = metaRes.data?.data;
      const rulesBody = rulesRes.data?.data;
      if (metaBody?.available && metaBody.metadata) {
        setMetadata(metaBody.metadata);
        setAvailable(true);
      } else {
        setMetadata(null);
        setAvailable(false);
      }

      if (rulesBody?.available && rulesBody.data) {
        setRulesData(rulesBody.data);
      } else {
        setRulesData({ items: [], total: 0, page: 1, total_pages: 1 });
      }
    } catch {
      setAvailable(false);
      setMetadata(null);
      setRulesData({ items: [], total: 0, page: 1, total_pages: 1 });
    } finally {
      setLoading(false);
    }
  }, [datasetId, algorithm, sortBy, search, page]);

  useEffect(() => {
    fetchMiningData();
  }, [fetchMiningData]);

  return (
    <div className="space-y-5">
      {/* Controls & Provenance Header */}
      <div className="bg-white rounded-2xl border border-gray-200 p-5 space-y-4">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-brand-900 text-limeaccent flex items-center justify-center">
              <GitBranch className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 flex-wrap">
                <h2 className="text-base font-black text-charcoal">Association-Rule Mining Inspector</h2>
                {metadata && (
                  <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-200">
                    {metadata.is_synthetic ? 'Synthetic Training Dataset' : 'Non-Synthetic Dataset'} · {metadata.dataset_id}
                  </span>
                )}
              </div>
              <p className="text-xs text-gray-600">
                Genuine Phase 4 rules mined strictly from held-in training splits ({metadata?.provenance?.dataset_group || 'FP-Growth & ECLAT'})
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2 text-xs">
            <select
              aria-label="Dataset"
              value={datasetId}
              onChange={(e) => { setDatasetId(e.target.value); setPage(1); }}
              className="px-3 py-2 rounded-xl border border-gray-200 font-bold text-charcoal bg-white"
            >
              <option value="basketiq_synthetic">BasketIQ Synthetic (180 SKUs)</option>
              <option value="legacy_instacart">Legacy Instacart (30 Products)</option>
            </select>

            <select
              aria-label="Algorithm"
              value={algorithm}
              onChange={(e) => { setAlgorithm(e.target.value); setPage(1); }}
              className="px-3 py-2 rounded-xl border border-gray-200 font-bold text-charcoal bg-white"
            >
              <option value="fp_growth">FP-Growth (FP-Tree)</option>
              <option value="eclat">ECLAT (Vertical TID-Sets)</option>
            </select>

            <select
              aria-label="Sort By"
              value={sortBy}
              onChange={(e) => { setSortBy(e.target.value); setPage(1); }}
              className="px-3 py-2 rounded-xl border border-gray-200 font-bold text-charcoal bg-white"
            >
              <option value="confidence">Sort: Confidence</option>
              <option value="lift">Sort: Lift</option>
              <option value="support">Sort: Support</option>
            </select>
          </div>
        </div>

        {/* Summary KPI Strip */}
        {metadata && (
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 pt-1">
            <div className="p-3 rounded-xl bg-ivory border border-gray-200">
              <span className="text-[11px] font-bold text-gray-500 uppercase block">Training Orders (N)</span>
              <span className="text-lg font-black text-charcoal">{metadata.total_training_transactions}</span>
            </div>
            <div className="p-3 rounded-xl bg-ivory border border-gray-200">
              <span className="text-[11px] font-bold text-gray-500 uppercase block">Frequent Itemsets</span>
              <span className="text-lg font-black text-charcoal">{metadata.frequent_itemset_count}</span>
            </div>
            <div className="p-3 rounded-xl bg-ivory border border-gray-200">
              <span className="text-[11px] font-bold text-gray-500 uppercase block">Association Rules</span>
              <span className="text-lg font-black text-brand-700">{metadata.rule_count}</span>
            </div>
            <div className="p-3 rounded-xl bg-ivory border border-gray-200">
              <span className="text-[11px] font-bold text-gray-500 uppercase block">Min Support / Conf</span>
              <span className="text-sm font-black text-charcoal">
                {metadata.min_support} / {metadata.min_confidence}
              </span>
            </div>
            <div className="p-3 rounded-xl bg-ivory border border-gray-200">
              <span className="text-[11px] font-bold text-gray-500 uppercase block">Min Lift / Test Held Out</span>
              <span className="text-sm font-black text-charcoal">
                {metadata.min_lift} / {metadata.test_transactions_excluded} excluded
              </span>
            </div>
          </div>
        )}

        {/* Search Input */}
        <div className="relative">
          <Search className="w-4 h-4 text-gray-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            placeholder="Filter discovered rules by product name or SKU (e.g. Atta, Rice, Detergent, Tea)..."
            className="w-full pl-10 pr-4 py-2.5 text-xs rounded-xl border border-gray-200 focus:outline-none focus:ring-2 focus:ring-brand-500"
          />
        </div>
      </div>

      {/* Rules Table or Graceful Unavailable State */}
      {!available && !loading ? (
        <div className="bg-amber-50 border border-amber-200 rounded-2xl p-6 flex items-center gap-3 text-xs text-amber-900">
          <AlertCircle className="w-5 h-5 shrink-0 text-amber-700" />
          <div>
            <p className="font-bold">AI Mining Service Currently Unavailable</p>
            <p className="text-amber-800 mt-0.5">
              Start the FastAPI service (`ai-service`) after generating Phase 4 artifacts via `scripts/run_phase4_mining.py` to inspect mined association rules.
            </p>
          </div>
        </div>
      ) : (
        <div className="bg-white rounded-2xl border border-gray-200 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="bg-ivory border-b border-gray-200 text-gray-600 font-extrabold uppercase tracking-wider">
                  <th className="p-3.5">Antecedent(s)</th>
                  <th className="p-3.5">Consequent(s)</th>
                  <th className="p-3.5 text-right">Count</th>
                  <th className="p-3.5 text-right">Support</th>
                  <th className="p-3.5 text-right">Confidence</th>
                  <th className="p-3.5 text-right">Lift</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="p-8 text-center text-gray-500">Loading verified association rules...</td>
                  </tr>
                ) : rulesData.items.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="p-8 text-center text-gray-500">
                      <Database className="w-5 h-5 mx-auto mb-1 text-gray-400" />
                      No matching association rules for the current filter.
                    </td>
                  </tr>
                ) : (
                  rulesData.items.map((r) => (
                    <tr key={r.rule_id} className="hover:bg-gray-50/70">
                      <td className="p-3.5 font-semibold text-charcoal">
                        {(r.antecedent_names || r.antecedent || []).join(' + ')}
                      </td>
                      <td className="p-3.5 font-bold text-brand-800">
                        {(r.consequent_names || r.consequent || []).join(' + ')}
                      </td>
                      <td className="p-3.5 text-right font-mono text-gray-700">
                        {r.combined_support_count}
                      </td>
                      <td className="p-3.5 text-right font-mono text-gray-700">
                        {Number(r.support).toFixed(4)}
                      </td>
                      <td className="p-3.5 text-right font-mono font-bold text-charcoal">
                        {(Number(r.confidence) * 100).toFixed(1)}%
                      </td>
                      <td className="p-3.5 text-right font-mono font-extrabold text-brand-700">
                        {Number(r.lift).toFixed(2)}x
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>

          <div className="px-4 py-3 border-t border-gray-200 flex items-center justify-between text-xs text-gray-600 bg-ivory/60">
            <span>
              Page {rulesData.page} of {rulesData.total_pages} ({rulesData.total} matching rules)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                className="px-3 py-1 rounded-lg border border-gray-200 bg-white font-bold disabled:opacity-40"
              >
                Previous
              </button>
              <button
                type="button"
                disabled={page >= (rulesData.total_pages || 1)}
                onClick={() => setPage((p) => p + 1)}
                className="px-3 py-1 rounded-lg border border-gray-200 bg-white font-bold disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
