import React, { useState, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { Sliders, ArrowRight, AlertCircle, Scale } from 'lucide-react';
import {
  BVS_FACTORS_META,
  BVS_WEIGHT_PROFILES,
  HERO_RULE_NETWORK,
} from '../../data/researchArtifacts';

export const BvsFormulaSection = () => {
  const [profileKey, setProfileKey] = useState('balanced');
  const [hideProfitability, setHideProfitability] = useState(false);
  const [coldStart, setColdStart] = useState(false);

  const activeProfile = BVS_WEIGHT_PROFILES[profileKey];

  const effectiveWeights = useMemo(() => {
    const raw = { ...activeProfile.weights };
    const availableKeys = Object.keys(raw).filter((k) => {
      if (hideProfitability && k === 'P') return false;
      if (coldStart && (k === 'R' || k === 'T')) return false;
      return true;
    });
    const denom = availableKeys.reduce((acc, k) => acc + raw[k], 0);
    const out = {};
    Object.keys(raw).forEach((k) => {
      out[k] = availableKeys.includes(k) ? raw[k] / denom : 0;
    });
    return { weights: out, denom };
  }, [activeProfile, hideProfitability, coldStart]);

  const scoredDemo = useMemo(() => {
    return HERO_RULE_NETWORK.candidates
      .slice(0, 3)
      .map((c) => {
        const w = effectiveWeights.weights;
        const score =
          w.A * c.factors.A +
          w.R * c.factors.R_repeat +
          w.P * c.factors.P +
          w.S * c.factors.S +
          w.N * c.factors.N +
          w.T * c.factors.T_repeat;
        return { ...c, score };
      })
      .sort((a, b) => b.score - a.score);
  }, [effectiveWeights]);

  return (
    <section className="bg-white rounded-3xl border border-slateborder shadow-card p-6 sm:p-10 space-y-8">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div className="space-y-2 max-w-3xl">
          <span className="inline-flex items-center gap-1.5 text-[11px] font-extrabold uppercase tracking-wider px-3 py-1 rounded-full bg-brand-50 text-brand-800 border border-brand-200">
            <Scale className="w-3.5 h-3.5" />
            Primary Research Contribution
          </span>
          <h2 className="text-2xl sm:text-3xl font-extrabold text-charcoal tracking-tight">
            Unified Business Value Score (BVS)
          </h2>
          <p className="text-sm sm:text-base text-gray-600 leading-relaxed">
            Instead of ranking recommendations solely by co-occurrence frequency, BasketIQ computes a transparent linear score across six normalized dimensions.
          </p>
        </div>

        <Link
          to="/admin?tab=bvs_lab"
          className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-brand-900 text-white hover:bg-brand-800 text-xs sm:text-sm font-bold transition-colors self-start lg:self-auto"
        >
          <Sliders className="w-4 h-4 text-limeaccent" />
          Open BVS Explainability Lab
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {/* Prominent Formula Box */}
      <div className="bg-brand-900 text-white rounded-2xl p-5 sm:p-6 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <p className="text-[11px] font-bold uppercase tracking-wider text-limeaccent">
            Implemented Balanced Scoring Formula
          </p>
          <p className="font-mono text-base sm:text-xl lg:text-2xl font-extrabold tracking-tight mt-1">
            BVS = 0.30A + 0.25R + 0.15P + 0.10S + 0.10N + 0.10T
          </p>
        </div>
        <div className="bg-brand-800/90 border border-brand-700 rounded-xl px-4 py-3 text-xs text-brand-100 max-w-md leading-relaxed">
          <strong className="text-white">Methodological Disclosure:</strong> These are{' '}
          <strong className="text-limeaccent">implemented engineering weights</strong>, not experimentally optimized parameters. When a factor is unavailable (e.g., cold-start <code className="text-limeaccent">R/T</code> or missing UCI cost <code className="text-limeaccent">P</code>), weights renormalize proportionally over available factors.
        </div>
      </div>

      {/* 6-Component Visual Breakdown + Interactive Simulator */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left: 6 Factors */}
        <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-3.5">
          {BVS_FACTORS_META.map((f) => {
            const effPct = (effectiveWeights.weights[f.key] * 100).toFixed(1);
            const disabled = effectiveWeights.weights[f.key] === 0;
            return (
              <div
                key={f.key}
                className={`rounded-2xl border p-4 transition-colors ${
                  disabled
                    ? 'bg-gray-50 border-gray-200 opacity-60'
                    : 'bg-ivory border-slateborder'
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span
                      className="w-7 h-7 rounded-lg text-white text-xs font-extrabold flex items-center justify-center"
                      style={{ backgroundColor: f.color }}
                    >
                      {f.key}
                    </span>
                    <span className="text-sm font-extrabold text-charcoal">{f.name}</span>
                  </div>
                  <span className="text-xs font-extrabold text-brand-800">
                    {disabled ? 'Omitted' : `${effPct}%`}
                  </span>
                </div>
                <div className="w-full h-1.5 bg-gray-200 rounded-full overflow-hidden mt-3">
                  <div
                    className="h-full rounded-full transition-all"
                    style={{
                      width: `${Math.min(100, Number(effPct) * 2.2)}%`,
                      backgroundColor: f.color,
                    }}
                  />
                </div>
                <p className="text-xs text-gray-600 mt-2.5 leading-relaxed">{f.formula}</p>
                <p className="text-[11px] font-semibold text-gray-500 mt-1">{f.source}</p>
              </div>
            );
          })}
        </div>

        {/* Right: Synchronized Interactive Renormalization & Re-ranking Demo */}
        <div className="lg:col-span-5 bg-ivory rounded-2xl border border-slateborder p-5 space-y-4">
          <div className="space-y-1">
            <h3 className="text-sm font-extrabold text-charcoal">
              Interactive Weight &amp; Renormalization Explorer
            </h3>
            <p className="text-xs text-gray-600">
              Test how frozen weight profiles and missing-factor renormalization affect real candidate rankings for <span className="font-semibold">Unpolished Toor Dal (BIQ-011)</span>.
            </p>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {Object.entries(BVS_WEIGHT_PROFILES).map(([key, prof]) => (
              <button
                key={key}
                type="button"
                onClick={() => setProfileKey(key)}
                className={`px-3 py-1.5 rounded-xl text-xs font-bold border transition-colors ${
                  profileKey === key
                    ? 'bg-brand-900 text-limeaccent border-brand-900'
                    : 'bg-white text-charcoal border-slateborder hover:border-brand-400'
                }`}
              >
                {prof.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap gap-3 text-xs">
            <label className="inline-flex items-center gap-2 cursor-pointer font-semibold text-charcoal">
              <input
                type="checkbox"
                checked={coldStart}
                onChange={(e) => setColdStart(e.target.checked)}
                className="rounded border-gray-300 text-brand-700 focus:ring-brand-600"
              />
              Simulate Cold-Start (No R, T)
            </label>
            <label className="inline-flex items-center gap-2 cursor-pointer font-semibold text-charcoal">
              <input
                type="checkbox"
                checked={hideProfitability}
                onChange={(e) => setHideProfitability(e.target.checked)}
                className="rounded border-gray-300 text-brand-700 focus:ring-brand-600"
              />
              Simulate Missing Cost (No P)
            </label>
          </div>

          {(coldStart || hideProfitability) && (
            <div className="flex items-start gap-2 bg-amber-50 border border-amber-200 rounded-xl p-2.5 text-[11px] text-amber-900">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>
                Active weight denominator = <strong>{effectiveWeights.denom.toFixed(2)}</strong>. Remaining weights are divided by {effectiveWeights.denom.toFixed(2)} so they sum to 1.00.
              </span>
            </div>
          )}

          <div className="space-y-2 pt-1">
            {scoredDemo.map((item, idx) => (
              <div
                key={item.sku}
                className={`rounded-xl border p-3 flex items-center justify-between gap-3 ${
                  idx === 0
                    ? 'bg-white border-brand-700 shadow-xs'
                    : 'bg-white/70 border-slateborder'
                }`}
              >
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-extrabold px-2 py-0.5 rounded-md bg-brand-900 text-limeaccent">
                      #{idx + 1}
                    </span>
                    <span className="text-xs font-extrabold text-charcoal truncate">
                      {item.name}
                    </span>
                  </div>
                  <p className="text-[11px] text-gray-500 mt-1">
                    Trad Rank #{item.traditionalRank} · Lift {item.lift.toFixed(2)}x · Margin {item.marginPct}%
                  </p>
                </div>
                <div className="text-right flex-shrink-0">
                  <p className="text-sm font-extrabold text-brand-900">
                    {(item.score * 100).toFixed(2)}
                  </p>
                  <p className="text-[10px] font-semibold text-gray-500">BVS / 100</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
};
