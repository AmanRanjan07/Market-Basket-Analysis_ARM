import React, { useState } from 'react';
import { Sparkles, HelpCircle, Plus, ChevronDown, ChevronUp } from 'lucide-react';
import { formatINR } from '../../utils/currency';

export const AssistantSmartAdditions = ({ items, onAddProduct }) => {
  const [expandedSku, setExpandedSku] = useState(null);

  if (!items || items.length === 0) return null;

  return (
    <section
      aria-label="Smart basket additions from Enhanced MBA"
      className="rounded-2xl border border-[#1B4D3E]/15 bg-[#FAFAF5] p-3.5 space-y-2.5"
    >
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <span className="inline-flex items-center justify-center w-5 h-5 rounded-md bg-[#A3E635] text-[#10271F]">
            <Sparkles className="w-3.5 h-3.5" />
          </span>
          <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#10271F]">
            Optional Smart Basket Additions
          </h4>
        </div>
        <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-[#1B4D3E]/10 text-[#1B4D3E]">
          Enhanced MBA · BVS
        </span>
      </div>

      <p className="text-[11px] text-gray-600 leading-snug">
        Separate from required recipe items — ranked by Business Value Score, rule lift, and shopping context.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
        {items.map((entry) => {
          const prod = entry.product;
          if (!prod) return null;
          const isExpanded = expandedSku === prod.sku;
          return (
            <div
              key={prod.sku || prod.id}
              className="rounded-xl border border-gray-200 bg-white p-2.5 shadow-xs flex flex-col justify-between gap-2"
            >
              <div className="flex items-start gap-2.5">
                {prod.imageUrl ? (
                  <img
                    src={prod.imageUrl}
                    alt={prod.name}
                    className="w-11 h-11 rounded-lg object-cover bg-gray-50 flex-shrink-0 border border-gray-100"
                  />
                ) : (
                  <div className="w-11 h-11 rounded-lg bg-gray-100 flex-shrink-0" />
                )}
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-bold text-[#18201B] line-clamp-2 leading-tight">
                    {prod.name}
                  </p>
                  <p className="text-[11px] text-gray-500 mt-0.5">{prod.unit}</p>
                </div>
              </div>

              <div className="flex items-center justify-between gap-2 pt-1 border-t border-gray-100">
                <span className="text-xs font-extrabold text-[#10271F]">
                  {formatINR(prod.price)}
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setExpandedSku(isExpanded ? null : prod.sku)}
                    aria-expanded={isExpanded}
                    className="inline-flex items-center gap-1 text-[10px] font-bold text-[#1B4D3E] hover:text-[#10271F] px-1.5 py-1 rounded-md hover:bg-emerald-50 transition-colors"
                  >
                    <HelpCircle className="w-3 h-3" />
                    Why this?
                    {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                  </button>
                  <button
                    type="button"
                    onClick={() => onAddProduct(prod.id, 1, prod.name)}
                    disabled={!prod.id || prod.stockQuantity <= 0}
                    className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-[#10271F] text-[#A3E635] text-[11px] font-bold hover:bg-[#1B4D3E] disabled:opacity-40 transition-colors"
                  >
                    <Plus className="w-3 h-3" />
                    Add
                  </button>
                </div>
              </div>

              {isExpanded && (
                <div className="rounded-lg bg-[#FAFAF5] border border-gray-200 p-2 text-[11px] text-gray-700 leading-relaxed">
                  {entry.whyThis}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
};
