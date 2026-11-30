import React, { useState, useMemo } from 'react';
import { GitMerge, Sparkles, CheckCircle2, Info } from 'lucide-react';
import { HERO_RULE_NETWORK, BVS_WEIGHT_PROFILES } from '../../data/researchArtifacts';

const computeBvs = (factors, isColdStart) => {
  const w = BVS_WEIGHT_PROFILES.balanced.weights;
  if (isColdStart) {
    // Missing-factor renormalization when R and T are unavailable (cold-start)
    const availWeight = w.A + w.P + w.S + w.N; // 0.65
    return (
      (w.A * factors.A + w.P * factors.P + w.S * factors.S + w.N * factors.N) /
      availWeight
    );
  }
  return (
    w.A * factors.A +
    w.R * factors.R_repeat +
    w.P * factors.P +
    w.S * factors.S +
    w.N * factors.N +
    w.T * factors.T_repeat
  );
};

const NODE_COORDS = [
  { x: 430, y: 42 },
  { x: 455, y: 112 },
  { x: 460, y: 184 },
  { x: 445, y: 256 },
  { x: 410, y: 322 },
];

export const HeroAssociationGraph = () => {
  const [contextMode, setContextMode] = useState('repeat'); // 'repeat' | 'cold_start'
  const [selectedSku, setSelectedSku] = useState(HERO_RULE_NETWORK.candidates[0].sku);

  const isColdStart = contextMode === 'cold_start';

  const rankedCandidates = useMemo(() => {
    return HERO_RULE_NETWORK.candidates
      .map((c) => ({
        ...c,
        bvs: computeBvs(c.factors, isColdStart),
      }))
      .sort((a, b) => b.bvs - a.bvs)
      .map((c, idx) => ({ ...c, bvsRank: idx + 1 }));
  }, [isColdStart]);

  const activeCandidate =
    rankedCandidates.find((c) => c.sku === selectedSku) || rankedCandidates[0];
  const topRecommendation = rankedCandidates[0];

  return (
    <div className="bg-white rounded-3xl border border-slateborder shadow-card overflow-hidden">
      {/* Header Bar */}
      <div className="px-5 py-3.5 bg-brand-900 text-white flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <GitMerge className="w-4 h-4 text-limeaccent" />
          <span className="text-xs font-bold tracking-wide uppercase">
            Live Rule Network · Real Mined FP-Growth Rules
          </span>
        </div>

        <div className="flex items-center gap-1.5 bg-brand-800 p-1 rounded-xl">
          <button
            type="button"
            onClick={() => setContextMode('repeat')}
            className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-colors ${
              !isColdStart
                ? 'bg-limeaccent text-brand-900'
                : 'text-brand-100 hover:text-white'
            }`}
          >
            Repeat Shopper (6 Factors)
          </button>
          <button
            type="button"
            onClick={() => setContextMode('cold_start')}
            className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition-colors ${
              isColdStart
                ? 'bg-limeaccent text-brand-900'
                : 'text-brand-100 hover:text-white'
            }`}
          >
            Cold-Start (R/T Renormalized)
          </button>
        </div>
      </div>

      {/* SVG Graph + Interactive Inspector */}
      <div className="p-4 sm:p-5 space-y-4">
        <div className="bg-ivory rounded-2xl border border-slateborder p-3 overflow-x-auto">
          <svg
            viewBox="0 0 640 364"
            className="w-full h-auto min-w-[460px]"
            role="img"
            aria-label="Association rule network from Unpolished Toor Dal to 5 candidate products"
          >
            {/* Edges */}
            {rankedCandidates.map((cand, idx) => {
              const coord = NODE_COORDS[idx];
              const isSelected = cand.sku === activeCandidate.sku;
              const isTop = cand.bvsRank === 1;
              const strokeWidth = isSelected ? 3.2 : isTop ? 2.6 : 1.6;
              const strokeColor = isSelected
                ? '#10271F'
                : isTop
                ? '#65A30D'
                : '#B8D7C8';

              return (
                <g key={cand.ruleId} className="cursor-pointer" onClick={() => setSelectedSku(cand.sku)}>
                  <path
                    d={`M 185 182 C 280 182, 310 ${coord.y}, ${coord.x - 10} ${coord.y}`}
                    fill="none"
                    stroke={strokeColor}
                    strokeWidth={strokeWidth}
                    strokeDasharray={isSelected ? 'none' : isTop ? 'none' : '4 3'}
                  />
                  {/* Edge metric pill */}
                  <rect
                    x={272}
                    y={(182 + coord.y) / 2 - 10}
                    width={84}
                    height={20}
                    rx={10}
                    fill={isSelected ? '#10271F' : '#FFFFFF'}
                    stroke={isSelected ? '#10271F' : '#E5E7E3'}
                  />
                  <text
                    x={314}
                    y={(182 + coord.y) / 2 + 3.5}
                    textAnchor="middle"
                    fontSize="9.5"
                    fontWeight="700"
                    fill={isSelected ? '#A3E635' : '#18201B'}
                  >
                    Lift {cand.lift.toFixed(2)}x
                  </text>
                </g>
              );
            })}

            {/* Antecedent Root Node */}
            <g>
              <rect
                x={14}
                y={132}
                width={172}
                height={100}
                rx={16}
                fill="#10271F"
                stroke="#A3E635"
                strokeWidth="2"
              />
              <text x={28} y={154} fontSize="9.5" fontWeight="800" fill="#A3E635">
                ANTECEDENT · {HERO_RULE_NETWORK.antecedent.sku}
              </text>
              <text x={28} y={175} fontSize="12" fontWeight="800" fill="#FFFFFF">
                Unpolished Toor Dal
              </text>
              <text x={28} y={192} fontSize="10.5" fontWeight="600" fill="#DCEBE4">
                (Arhar) · 1 kg
              </text>
              <text x={28} y={215} fontSize="9.5" fontWeight="600" fill="#B8D7C8">
                425 training baskets
              </text>
            </g>

            {/* Candidate Consequent Nodes */}
            {rankedCandidates.map((cand, idx) => {
              const coord = NODE_COORDS[idx];
              const isSelected = cand.sku === activeCandidate.sku;
              const isTop = cand.bvsRank === 1;
              return (
                <g
                  key={cand.sku}
                  className="cursor-pointer"
                  onClick={() => setSelectedSku(cand.sku)}
                >
                  <rect
                    x={coord.x}
                    y={coord.y - 26}
                    width={198}
                    height={52}
                    rx={12}
                    fill={isSelected ? '#10271F' : isTop ? '#F1F7F4' : '#FFFFFF'}
                    stroke={isSelected ? '#A3E635' : isTop ? '#1F5E4B' : '#E5E7E3'}
                    strokeWidth={isSelected || isTop ? 2 : 1.2}
                  />
                  <text
                    x={coord.x + 12}
                    y={coord.y - 6}
                    fontSize="10.5"
                    fontWeight="800"
                    fill={isSelected ? '#FFFFFF' : '#18201B'}
                  >
                    #{cand.bvsRank} {cand.name.slice(0, 22)}
                    {cand.name.length > 22 ? '…' : ''}
                  </text>
                  <text
                    x={coord.x + 12}
                    y={coord.y + 12}
                    fontSize="9.5"
                    fontWeight="700"
                    fill={isSelected ? '#A3E635' : '#1F5E4B'}
                  >
                    BVS {(cand.bvs * 100).toFixed(1)} · Conf {(cand.confidence * 100).toFixed(1)}% · Trad #{cand.traditionalRank}
                  </text>
                </g>
              );
            })}
          </svg>
        </div>

        {/* Selected Node Detail Strip */}
        <div className="bg-brand-50/70 rounded-2xl border border-brand-200 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] font-extrabold uppercase tracking-wider px-2 py-0.5 rounded-full bg-brand-900 text-limeaccent">
                  BVS Rank #{activeCandidate.bvsRank}
                </span>
                <span className="text-[11px] font-bold text-gray-600">
                  {activeCandidate.ruleId} · Traditional Rank #{activeCandidate.traditionalRank}
                </span>
              </div>
              <h3 className="text-sm sm:text-base font-extrabold text-charcoal mt-1">
                {activeCandidate.name} ({activeCandidate.pack}) · ₹{activeCandidate.priceINR}
              </h3>
            </div>

            <div className="text-right">
              <p className="text-[10px] font-bold uppercase tracking-wider text-gray-500">
                Business Value Score
              </p>
              <p className="text-2xl font-extrabold text-brand-900">
                {(activeCandidate.bvs * 100).toFixed(2)}
                <span className="text-xs font-bold text-gray-500">/100</span>
              </p>
            </div>
          </div>

          <div className="grid grid-cols-3 sm:grid-cols-6 gap-2 text-center">
            {[
              { k: 'A', val: activeCandidate.factors.A, label: 'Strength' },
              { k: 'R', val: isColdStart ? null : activeCandidate.factors.R_repeat, label: 'Relevance' },
              { k: 'P', val: activeCandidate.factors.P, label: 'Profit' },
              { k: 'S', val: activeCandidate.factors.S, label: 'Stability' },
              { k: 'N', val: activeCandidate.factors.N, label: 'Novelty' },
              { k: 'T', val: isColdStart ? null : activeCandidate.factors.T_repeat, label: 'Temporal' },
            ].map((f) => (
              <div key={f.k} className="bg-white rounded-xl border border-slateborder py-1.5 px-2">
                <p className="text-[10px] font-bold text-gray-500">
                  {f.k} · {f.label}
                </p>
                <p className="text-xs font-extrabold text-charcoal mt-0.5">
                  {f.val === null ? 'N/A' : f.val.toFixed(2)}
                </p>
              </div>
            ))}
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-gray-700 pt-1 border-t border-brand-200/70">
            <div className="flex items-start gap-1.5 flex-1 min-w-[220px]">
              <Info className="w-4 h-4 text-brand-700 flex-shrink-0 mt-0.5" />
              <span>{activeCandidate.whySelected}</span>
            </div>
            <div className="flex items-center gap-1.5 text-[11px] font-bold text-brand-800 bg-white px-2.5 py-1 rounded-lg border border-brand-200">
              <CheckCircle2 className="w-3.5 h-3.5 text-brand-600" />
              Selected Top-1: {topRecommendation.sku}
            </div>
          </div>
        </div>

        <p className="text-[11px] text-gray-500 flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-brand-600 flex-shrink-0" />
          Source: {HERO_RULE_NETWORK.datasetLabel}. Click any node or edge to inspect real mined metrics.
        </p>
      </div>
    </div>
  );
};
