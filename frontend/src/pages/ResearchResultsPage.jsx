import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BarChart3,
  AlertTriangle,
  CheckCircle2,
  XCircle,
  Clock,
  FlaskConical,
  ShoppingBag,
} from 'lucide-react';
import {
  DATASETS_COMPARISON,
  SYNTHETIC_PAIRED_COMPARISONS,
  ABLATION_VARIANTS,
  RESEARCH_LIMITATIONS,
} from '../data/researchArtifacts';

const MetricBarChart = ({ title, subtitle, rows, maxVal = 1, unit = '%', isPct = true }) => (
  <div className="bg-white rounded-3xl border border-slateborder shadow-card p-6 space-y-4">
    <div>
      <h3 className="text-base sm:text-lg font-extrabold text-charcoal">{title}</h3>
      <p className="text-xs text-gray-600 mt-0.5">{subtitle}</p>
    </div>
    <div className="space-y-3">
      {rows.map((r) => {
        const display =
          r.value === null || r.value === undefined
            ? 'N/A'
            : isPct
            ? `${(r.value * 100).toFixed(2)}%`
            : `${r.value.toFixed(4)}`;
        const widthPct =
          r.value === null || r.value === undefined
            ? 0
            : Math.min(100, Math.max(2, (r.value / maxVal) * 100));
        return (
          <div key={r.label} className="space-y-1">
            <div className="flex items-center justify-between text-xs">
              <span className="font-bold text-charcoal">{r.label}</span>
              <span className="font-mono font-extrabold text-brand-900">
                {display}
                {r.unitSuffix || (isPct ? '' : unit ? ` ${unit}` : '')}
              </span>
            </div>
            <div className="w-full h-3 bg-ivory rounded-full overflow-hidden border border-slateborder">
              <div
                className="h-full rounded-full transition-all"
                style={{ width: `${widthPct}%`, backgroundColor: r.color || '#10271F' }}
              />
            </div>
          </div>
        );
      })}
    </div>
  </div>
);

export const ResearchResultsPage = () => {
  const [selectedDsId, setSelectedDsId] = useState('basketiq_synthetic');
  const ds =
    DATASETS_COMPARISON.find((d) => d.datasetId === selectedDsId) ||
    DATASETS_COMPARISON[1];

  return (
    <div className="space-y-12 pb-12">
      {/* Header */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-10 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-900 text-limeaccent text-[11px] font-extrabold tracking-wider uppercase">
            <BarChart3 className="w-3.5 h-3.5" />
            Frozen Phase 9 Experimental Evaluation
          </span>
          <Link to="/" className="text-xs font-extrabold text-brand-800 hover:underline">
            ← Back to Research Overview
          </Link>
        </div>

        <h1 className="text-2xl sm:text-4xl font-extrabold text-charcoal tracking-tight">
          Comparative Evaluation &amp; Statistical Significance
        </h1>
        <p className="text-sm sm:text-base text-gray-600 max-w-3xl leading-relaxed">
          Held-out evaluation comparing Popularity Baseline, Traditional MBA, and Enhanced MBA (BVS) across three independent datasets. Metrics are never pooled across datasets, and both positive and negative/non-significant findings are reported transparently.
        </p>

        {/* Dataset Selector */}
        <div className="flex flex-wrap gap-2 pt-1">
          {DATASETS_COMPARISON.map((item) => (
            <button
              key={item.datasetId}
              type="button"
              onClick={() => setSelectedDsId(item.datasetId)}
              className={`px-4 py-2 rounded-xl text-xs sm:text-sm font-bold border transition-colors ${
                selectedDsId === item.datasetId
                  ? 'bg-brand-900 text-limeaccent border-brand-900'
                  : 'bg-ivory text-charcoal border-slateborder hover:border-brand-500'
              }`}
            >
              {item.groupLabel}: {item.title.split('(')[0].trim()}
            </button>
          ))}
        </div>
      </section>

      {/* Selected Dataset Headline Summary */}
      <section className="space-y-6">
        <div className="bg-brand-50/70 border border-brand-200 rounded-2xl p-4 sm:p-5 flex flex-wrap items-center justify-between gap-3">
          <div className="space-y-1">
            <span className="text-[11px] font-extrabold uppercase tracking-wider text-brand-800">
              {ds.groupLabel} · {ds.provenanceBadge}
            </span>
            <h2 className="text-lg sm:text-xl font-extrabold text-charcoal">{ds.title}</h2>
            <p className="text-xs text-gray-700">{ds.scientificInterpretation}</p>
          </div>
          <div className="text-right">
            <p className="text-[10px] font-bold uppercase tracking-wider text-gray-500">
              Held-Out Eligible Baskets
            </p>
            <p className="text-2xl font-extrabold text-brand-900">
              {ds.heldOutEligible.toLocaleString()}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <MetricBarChart
            title="Hit Rate@5 (Held-Out Test)"
            subtitle={`Higher is better · Dataset ${ds.groupLabel} (n=${ds.heldOutEligible.toLocaleString()})`}
            maxVal={ds.datasetId === 'legacy_instacart' ? 1.0 : 0.4}
            rows={[
              { label: 'Popularity Baseline', value: ds.popularityHR5, color: '#9CA3AF' },
              { label: 'Traditional MBA', value: ds.traditionalHR5, color: '#1F5E4B' },
              { label: 'Enhanced MBA (Balanced BVS)', value: ds.enhancedBalancedHR5, color: '#10271F' },
              ...(ds.assocStabilityHR5
                ? [{ label: 'Association + Stability (A+S)', value: ds.assocStabilityHR5, color: '#65A30D' }]
                : []),
            ]}
          />

          <MetricBarChart
            title="NDCG@5 & Novelty (Top-5)"
            subtitle={`Ranking quality (NDCG@5) and discovery novelty on ${ds.groupLabel}`}
            maxVal={ds.datasetId === 'legacy_instacart' ? 0.85 : 0.65}
            isPct={false}
            unit=""
            rows={[
              { label: 'Traditional NDCG@5', value: ds.traditionalNDCG5, color: '#1F5E4B' },
              { label: 'Enhanced Balanced NDCG@5', value: ds.enhancedBalancedNDCG5, color: '#10271F' },
              { label: 'Traditional Novelty', value: ds.traditionalNovelty, color: '#88BBA2' },
              { label: 'Enhanced Balanced Novelty', value: ds.enhancedNovelty, color: '#65A30D' },
            ]}
          />
        </div>

        {/* Margin & Algorithm Runtime Row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white rounded-3xl border border-slateborder shadow-card p-6 space-y-3">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-brand-700" />
              <h3 className="text-base sm:text-lg font-extrabold text-charcoal">
                FP-Growth vs. ECLAT Runtime &amp; Parity ({ds.groupLabel})
              </h3>
            </div>
            <p className="text-xs text-gray-600">
              Both algorithms produce 100% identical frequent itemsets ({ds.frequentItemsets.toLocaleString()}) and association rules ({ds.associationRules.toLocaleString()}) at min_support = {ds.primaryMinSupport}.
            </p>
            <div className="grid grid-cols-2 gap-4 pt-2">
              <div className="bg-ivory rounded-2xl border border-slateborder p-4">
                <p className="text-xs font-bold text-gray-500">FP-Growth Median Mining</p>
                <p className="text-2xl font-extrabold text-brand-900 mt-1">
                  {ds.fpGrowthMiningSec.toFixed(4)}s
                </p>
              </div>
              <div className="bg-ivory rounded-2xl border border-slateborder p-4">
                <p className="text-xs font-bold text-gray-500">ECLAT Median Mining</p>
                <p className="text-2xl font-extrabold text-brand-900 mt-1">
                  {ds.eclatMiningSec.toFixed(4)}s
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-3xl border border-slateborder shadow-card p-6 space-y-3">
            <h3 className="text-base sm:text-lg font-extrabold text-charcoal">
              Estimated Gross Margin % (Top-5 Recommendations)
            </h3>
            {ds.costsAvailable ? (
              <>
                <p className="text-xs text-gray-600">
                  Measured on Dataset C using synthetic demonstration cost proxies (p = 0.0005).
                </p>
                <div className="grid grid-cols-2 gap-4 pt-2">
                  <div className="bg-ivory rounded-2xl border border-slateborder p-4">
                    <p className="text-xs font-bold text-gray-500">Traditional MBA Margin</p>
                    <p className="text-2xl font-extrabold text-charcoal mt-1">
                      {ds.traditionalMarginPct.toFixed(2)}%
                    </p>
                  </div>
                  <div className="bg-brand-900 text-white rounded-2xl p-4">
                    <p className="text-xs font-bold text-brand-200">Enhanced Balanced Margin</p>
                    <p className="text-2xl font-extrabold text-limeaccent mt-1">
                      {ds.enhancedMarginPct.toFixed(2)}%
                    </p>
                  </div>
                </div>
              </>
            ) : (
              <div className="bg-amber-50 border border-amber-200 rounded-2xl p-4 text-xs text-amber-900 leading-relaxed">
                <strong>Profitability Unavailable:</strong> {ds.title} does not provide product wholesale cost data. BasketIQ does not fabricate margin labels; BVS automatically renormalizes weights across the remaining available factors.
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Statistical Significance Table (Dataset C) */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-8 space-y-5">
        <div className="space-y-1">
          <h2 className="text-xl sm:text-2xl font-extrabold text-charcoal">
            Cluster-Bootstrap Statistical Significance (Dataset C · 2,000 Replicates)
          </h2>
          <p className="text-xs sm:text-sm text-gray-600">
            Explicitly reports that Balanced Enhanced MBA&apos;s Hit Rate@5 (+1.53 pp, p = 0.0570) and NDCG@5 (+0.0085, p = 0.1464) improvements are <strong>not statistically significant</strong> at α = 0.05, whereas Association + Stability, Gross Margin %, and Novelty gains are statistically significant (p = 0.0005).
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slateborder text-[11px] uppercase tracking-wider text-gray-500">
                <th className="py-3 pr-4 font-extrabold">Metric</th>
                <th className="py-3 px-3 font-extrabold">Baseline</th>
                <th className="py-3 px-3 font-extrabold">Challenger</th>
                <th className="py-3 px-3 font-extrabold">Difference</th>
                <th className="py-3 px-3 font-extrabold">95% Bootstrap CI</th>
                <th className="py-3 px-3 font-extrabold">p-value</th>
                <th className="py-3 pl-3 font-extrabold">α = 0.05</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {SYNTHETIC_PAIRED_COMPARISONS.map((row) => (
                <tr key={`${row.metric}-${row.challenger}`}>
                  <td className="py-3 pr-4 font-extrabold text-charcoal">{row.metric}</td>
                  <td className="py-3 px-3 text-gray-600">{row.baseline}</td>
                  <td className="py-3 px-3 font-semibold text-charcoal">{row.challenger}</td>
                  <td className="py-3 px-3 font-mono font-bold text-brand-900">{row.diffLabel}</td>
                  <td className="py-3 px-3 font-mono text-xs text-gray-600">{row.ci95}</td>
                  <td className="py-3 px-3 font-mono font-bold text-charcoal">{row.pValue}</td>
                  <td className="py-3 pl-3">
                    {row.significant ? (
                      <span className="inline-flex items-center gap-1 text-xs font-bold text-brand-800 bg-brand-50 px-2.5 py-1 rounded-full">
                        <CheckCircle2 className="w-3.5 h-3.5 text-brand-600" />
                        Significant
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs font-bold text-amber-800 bg-amber-50 px-2.5 py-1 rounded-full">
                        <XCircle className="w-3.5 h-3.5 text-amber-600" />
                        Not Significant
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Ablation Study (13 Variants on Dataset C) */}
      <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-8 space-y-5">
        <div className="space-y-1">
          <h2 className="text-xl sm:text-2xl font-extrabold text-charcoal">
            13-Variant Component Ablation Study (Dataset C · min_support = 0.005)
          </h2>
          <p className="text-xs sm:text-sm text-gray-600">
            Isolates the contribution of each BVS factor individually (A + X) and via leave-one-out removal (LeaveOut_X).
          </p>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse text-xs sm:text-sm">
            <thead>
              <tr className="border-b border-slateborder text-[11px] uppercase tracking-wider text-gray-500">
                <th className="py-3 pr-4 font-extrabold">Variant</th>
                <th className="py-3 px-3 font-extrabold">Hit Rate@5</th>
                <th className="py-3 px-3 font-extrabold">NDCG@5</th>
                <th className="py-3 px-3 font-extrabold">MRR</th>
                <th className="py-3 px-3 font-extrabold">Est. Margin %</th>
                <th className="py-3 pl-3 font-extrabold">Novelty</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {ABLATION_VARIANTS.map((v) => {
                const highlight =
                  v.variant === 'Full_BVS_Balanced' ||
                  v.variant === 'A_plus_S' ||
                  v.variant === 'traditional_0.005';
                return (
                  <tr
                    key={v.variant}
                    className={highlight ? 'bg-brand-50/50 font-semibold' : ''}
                  >
                    <td className="py-2.5 pr-4 font-extrabold text-charcoal">{v.label}</td>
                    <td className="py-2.5 px-3 font-mono">{(v.hr5 * 100).toFixed(2)}%</td>
                    <td className="py-2.5 px-3 font-mono">{v.ndcg5.toFixed(4)}</td>
                    <td className="py-2.5 px-3 font-mono">{v.mrr.toFixed(4)}</td>
                    <td className="py-2.5 px-3 font-mono">{v.margin.toFixed(2)}%</td>
                    <td className="py-2.5 pl-3 font-mono">{v.novelty.toFixed(4)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>

      {/* Limitations & Next Actions */}
      <section className="bg-white rounded-3xl border border-slateborder p-6 sm:p-8 space-y-5">
        <div className="flex items-center gap-2">
          <AlertTriangle className="w-5 h-5 text-amber-600" />
          <h2 className="text-lg sm:text-xl font-extrabold text-charcoal">
            Dataset-Specific Limitations &amp; Research Transparency
          </h2>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {RESEARCH_LIMITATIONS.map((lim) => (
            <div key={lim.title} className="bg-ivory rounded-2xl border border-slateborder p-4">
              <h3 className="text-xs font-extrabold text-charcoal">{lim.title}</h3>
              <p className="text-xs text-gray-600 mt-1 leading-relaxed">{lim.detail}</p>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-3 pt-2">
          <Link
            to="/admin?tab=research"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-xs font-bold"
          >
            <FlaskConical className="w-4 h-4 text-limeaccent" />
            Open Admin Evaluation Tab
          </Link>
          <Link
            to="/shop"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-limeaccent text-brand-900 hover:bg-limeaccent/90 text-xs font-extrabold"
          >
            <ShoppingBag className="w-4 h-4" />
            Launch Supermarket Demo
          </Link>
        </div>
      </section>
    </div>
  );
};
