import React, { useState } from 'react';
import { HelpCircle, ChevronDown } from 'lucide-react';

export const RecommendationExplainPopover = ({ rec, compact = false }) => {
  const [open, setOpen] = useState(false);

  if (!rec) return null;

  const tags = Array.isArray(rec.explanationTags) && rec.explanationTags.length > 0
    ? rec.explanationTags
    : rec.isAssociationRule
    ? ['Frequently paired']
    : ['Same category'];

  return (
    <div className="space-y-1.5">
      {/* Evidence-based consumer tags (never exposes cost/margin/raw profitability) */}
      <div className="flex flex-wrap items-center gap-1">
        {tags.slice(0, compact ? 1 : 2).map((tag) => (
          <span
            key={tag}
            className="text-[10px] font-bold px-2 py-0.5 rounded-md bg-brand-50 text-brand-800 border border-brand-200 truncate max-w-full"
          >
            {tag}
          </span>
        ))}
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          className="inline-flex items-center gap-1 text-[11px] font-bold text-brand-700 hover:text-brand-900 px-1 py-0.5 rounded transition-colors"
        >
          <HelpCircle className="w-3 h-3" />
          <span>Why this?</span>
          <ChevronDown className={`w-3 h-3 transition-transform ${open ? 'rotate-180' : ''}`} />
        </button>
      </div>

      {/* Collapsible Evidence Panel */}
      {open && (
        <div className="p-2.5 rounded-xl bg-ivory border border-slateborder text-[11px] text-charcoal space-y-1.5 bq-fade-up">
          <p className="leading-snug text-gray-800">{rec.reason}</p>
          {rec.isAssociationRule && rec.metricsAvailable && (
            <>
              <div className="flex flex-wrap gap-x-3 gap-y-1 pt-1 border-t border-gray-200 text-[10px] font-bold text-brand-900">
                {rec.support != null && <span>Support: {(rec.support * 100).toFixed(2)}%</span>}
                {rec.confidence != null && <span>Confidence: {(rec.confidence * 100).toFixed(1)}%</span>}
                {rec.lift != null && <span>Lift: {rec.lift.toFixed(2)}x</span>}
              </div>
              <p className="text-[10px] text-gray-600 leading-snug">
                Lift compares how often products co-occur versus independent purchases in demonstration baskets (association, not causation).
              </p>
            </>
          )}
        </div>
      )}
    </div>
  );
};
