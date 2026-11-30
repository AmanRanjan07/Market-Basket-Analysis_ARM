import React, { useState } from 'react';
import {
  Check,
  AlertTriangle,
  Info,
  Minus,
  Plus,
  ShoppingCart,
  ShieldCheck,
  Truck,
  Ban,
} from 'lucide-react';
import { formatINR } from '../../utils/currency';

const BUDGET_STATUS_STYLES = {
  WITHIN_BUDGET: {
    box: 'bg-emerald-50 border-emerald-200 text-emerald-950',
    badge: 'bg-emerald-600 text-white',
    label: 'Within Budget',
  },
  NEAR_BUDGET: {
    box: 'bg-lime-50 border-lime-300 text-lime-950',
    badge: 'bg-lime-700 text-white',
    label: 'Near Budget',
  },
  OVER_BUDGET: {
    box: 'bg-amber-50 border-amber-300 text-amber-950',
    badge: 'bg-amber-600 text-white',
    label: 'Over Budget',
  },
  INCOMPLETE_PLAN: {
    box: 'bg-red-50 border-red-200 text-red-950',
    badge: 'bg-red-600 text-white',
    label: 'Incomplete Plan',
  },
  NO_BUDGET_SET: {
    box: 'bg-[#FAFAF5] border-[#1B4D3E]/20 text-[#10271F]',
    badge: 'bg-[#10271F] text-[#A3E635]',
    label: 'Live Estimate',
  },
};

export const AssistantMealPlanCard = ({
  mealPlan,
  proposalId,
  onToggleIngredient,
  onUpdatePackQty,
  onSwapAlternative,
  onConfirmProposal,
  onValidateProposal,
  confirming,
}) => {
  const [reviewOpen, setReviewOpen] = useState(false);

  if (!mealPlan) return null;

  const bd = mealPlan.budgetBreakdown || {};
  const statusKey = bd.status || (mealPlan.budgetWarning ? 'OVER_BUDGET' : mealPlan.budget ? 'WITHIN_BUDGET' : 'NO_BUDGET_SET');
  const style = BUDGET_STATUS_STYLES[statusKey] || BUDGET_STATUS_STYLES.NO_BUDGET_SET;

  const selectedLines = mealPlan.ingredients.filter((i) => i.selected && i.matchedProduct);
  const subtotal = bd.itemsSubtotal ?? mealPlan.estimatedCost ?? 0;
  const deliveryFee = bd.deliveryFee ?? mealPlan.deliveryFee ?? 0;
  const totalPayable = bd.totalPayableEstimate ?? mealPlan.totalPayableEstimate ?? subtotal + deliveryFee;
  const target = bd.budgetTarget ?? mealPlan.budget;
  const progressPct = target && target > 0 ? Math.min(100, Math.round((totalPayable / target) * 100)) : 0;

  return (
    <div className="space-y-4">
      {/* Budget & Checkout Estimate Summary */}
      <div className={`rounded-2xl border p-4 space-y-2.5 ${style.box}`}>
        <div className="flex items-start justify-between gap-2">
          <div>
            <span className="text-[10px] font-extrabold uppercase tracking-wider text-gray-500 block">
              {mealPlan.dishName} · {mealPlan.servings} Servings
            </span>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span className="text-xl font-extrabold text-[#10271F]">
                {formatINR(totalPayable)}
              </span>
              <span className="text-xs text-gray-600">
                total est. (items {formatINR(subtotal)} + delivery {formatINR(deliveryFee)})
              </span>
            </div>
          </div>
          <span className={`text-[11px] font-bold px-2.5 py-1 rounded-full whitespace-nowrap ${style.badge}`}>
            {style.label}
          </span>
        </div>

        {target && target > 0 && (
          <div className="space-y-1">
            <div className="flex items-center justify-between text-[11px] font-semibold">
              <span>Budget Target ({bd.mode || 'strict'}): {formatINR(target)}</span>
              <span>
                {bd.budgetWarning
                  ? `Exceeds by ${formatINR(bd.budgetDifference)}`
                  : `${progressPct}% used`}
              </span>
            </div>
            <div className="w-full h-2 rounded-full bg-white/80 overflow-hidden border border-black/5">
              <div
                className={`h-full transition-all ${bd.budgetWarning ? 'bg-amber-500' : 'bg-[#1B4D3E]'}`}
                style={{ width: `${progressPct}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex items-center gap-1.5 text-[11px] font-medium text-gray-700">
          <Truck className="w-3.5 h-3.5 text-[#1B4D3E] flex-shrink-0" />
          {deliveryFee === 0 && subtotal >= 500 ? (
            <span>Qualifies for Free Delivery (orders ₹500+).</span>
          ) : subtotal > 0 ? (
            <span>Add {formatINR(Math.max(0, 500 - subtotal))} more in groceries to unlock Free Delivery (saves ₹40).</span>
          ) : (
            <span>Select at least one in-stock ingredient to build your basket.</span>
          )}
        </div>
      </div>

      {/* Explanatory Notes */}
      {mealPlan.notes && mealPlan.notes.length > 0 && (
        <div className="p-3 rounded-xl bg-white border border-gray-200 text-xs text-gray-700 space-y-1">
          {mealPlan.notes.map((note, idx) => (
            <div key={idx} className="flex items-start gap-2">
              <Info className="w-3.5 h-3.5 text-[#1B4D3E] flex-shrink-0 mt-0.5" />
              <span>{note}</span>
            </div>
          ))}
        </div>
      )}

      {/* Ingredient Grounding Cards */}
      <div className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#10271F]">
            Grounded Ingredients ({selectedLines.length}/{mealPlan.ingredients.length})
          </h4>
          <span className="text-[11px] text-gray-500">Uncheck pantry staples you already own</span>
        </div>

        {mealPlan.ingredients.map((ing, idx) => {
          const isMatched = ing.matchStatus === 'MATCHED' && ing.matchedProduct;
          const isExcluded = ing.matchStatus === 'EXCLUDED_PANTRY';
          const isUnavailable = ing.matchStatus === 'UNMATCHED' || ing.matchStatus === 'OUT_OF_STOCK';

          return (
            <div
              key={`${ing.normalizedConcept}-${idx}`}
              className={`p-3 rounded-xl border transition-all ${
                ing.selected && isMatched
                  ? 'bg-white border-gray-200 shadow-xs'
                  : 'bg-gray-50/80 border-gray-200/70 opacity-75'
              }`}
            >
              <div className="flex items-start gap-2.5">
                <input
                  type="checkbox"
                  aria-label={`Select ${ing.ingredientName}`}
                  checked={Boolean(ing.selected)}
                  disabled={!isMatched}
                  onChange={() => onToggleIngredient(idx)}
                  className="mt-1 w-4 h-4 accent-[#1B4D3E] rounded cursor-pointer disabled:cursor-not-allowed"
                />

                {isMatched && ing.matchedProduct.imageUrl ? (
                  <img
                    src={ing.matchedProduct.imageUrl}
                    alt={ing.matchedProduct.name}
                    className="w-11 h-11 rounded-lg object-cover bg-gray-50 border border-gray-100 flex-shrink-0"
                  />
                ) : (
                  <div className="w-11 h-11 rounded-lg bg-gray-100 border border-gray-200 flex items-center justify-center text-gray-400 flex-shrink-0">
                    <Ban className="w-4 h-4" />
                  </div>
                )}

                <div className="flex-1 min-w-0">
                  <div className="flex items-center flex-wrap gap-1.5">
                    <span className="text-xs font-bold text-[#18201B]">{ing.ingredientName}</span>
                    <span className="text-[10px] text-gray-500">({ing.recipeQuantity})</span>
                    {ing.required ? (
                      <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-emerald-50 text-[#1B4D3E] border border-[#1B4D3E]/15">
                        Required
                      </span>
                    ) : (
                      <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-slate-100 text-slate-600">
                        Optional
                      </span>
                    )}
                    {ing.isPantryStaple && (
                      <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200">
                        Pantry Staple
                      </span>
                    )}
                  </div>

                  {isMatched ? (
                    <>
                      <p className="text-[11px] text-gray-700 mt-0.5">
                        Matched: <strong>{ing.matchedProduct.name}</strong>
                      </p>
                      <p className="text-[10px] text-gray-500 mt-0.5">
                        Pack: {ing.packDescription || ing.matchedProduct.unit}
                        {ing.unusedQuantity && ing.unusedQuantity !== '0' ? ` · ${ing.unusedQuantity} spare` : ''}
                      </p>
                      <p className="text-xs font-extrabold text-[#10271F] mt-1">
                        {formatINR(ing.lineCost)}
                        <span className="text-[10px] font-medium text-gray-500 ml-1">
                          ({ing.packQuantity} × {formatINR(ing.pricePerPack)})
                        </span>
                      </p>
                    </>
                  ) : isExcluded ? (
                    <p className="text-[11px] text-amber-800 font-medium mt-0.5">
                      Excluded as pantry staple you already own (₹0.00).
                    </p>
                  ) : (
                    <p className="text-[11px] text-red-700 font-medium mt-0.5">
                      {ing.matchStatus === 'OUT_OF_STOCK'
                        ? 'Currently out of stock in BasketIQ store — excluded from total.'
                        : 'Unmatched — not available in current BasketIQ catalogue (₹0.00).'}
                    </p>
                  )}
                </div>

                {isMatched && ing.selected && (
                  <div className="flex items-center gap-1 bg-[#FAFAF5] border border-gray-200 rounded-full px-1.5 py-0.5">
                    <button
                      type="button"
                      aria-label={`Decrease quantity for ${ing.ingredientName}`}
                      onClick={() => onUpdatePackQty(idx, ing.packQuantity - 1)}
                      className="w-5 h-5 rounded-full bg-white text-gray-700 flex items-center justify-center hover:bg-gray-200"
                    >
                      <Minus className="w-3 h-3" />
                    </button>
                    <span className="text-xs font-bold text-[#10271F] min-w-[16px] text-center">
                      {ing.packQuantity}
                    </span>
                    <button
                      type="button"
                      aria-label={`Increase quantity for ${ing.ingredientName}`}
                      onClick={() => onUpdatePackQty(idx, ing.packQuantity + 1)}
                      className="w-5 h-5 rounded-full bg-[#10271F] text-[#A3E635] flex items-center justify-center hover:bg-[#1B4D3E]"
                    >
                      <Plus className="w-3 h-3" />
                    </button>
                  </div>
                )}
              </div>

              {isMatched && ing.alternatives && ing.alternatives.length > 0 && (
                <div className="mt-2 pt-2 border-t border-gray-100 flex items-center justify-between gap-2 flex-wrap text-[11px]">
                  <span className="text-gray-500 font-medium">Swap pack / brand:</span>
                  <div className="flex items-center flex-wrap gap-1.5">
                    {ing.alternatives.map((alt) => (
                      <button
                        key={alt.sku || alt.id}
                        type="button"
                        onClick={() => onSwapAlternative(idx, alt)}
                        className="px-2 py-0.5 rounded-md border border-gray-200 text-gray-700 hover:border-[#1B4D3E] hover:text-[#10271F] bg-white font-semibold"
                      >
                        {alt.name.split('—')[0].trim()} ({formatINR(alt.price, { compact: true })})
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {isUnavailable && (
                <div className="mt-1.5 flex items-center gap-1 text-[10px] text-gray-500">
                  <AlertTriangle className="w-3 h-3 text-amber-600" />
                  <span>Never fabricated or substituted with unrelated products.</span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Review & Explicit Confirmation Bar */}
      <div className="sticky bottom-0 z-10 rounded-2xl border border-[#1B4D3E]/20 bg-white p-3.5 shadow-lg space-y-2.5">
        {!reviewOpen ? (
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={selectedLines.length === 0}
              onClick={async () => {
                if (onValidateProposal) {
                  await onValidateProposal();
                }
                setReviewOpen(true);
              }}
              className="w-full py-3 rounded-xl bg-[#10271F] hover:bg-[#1B4D3E] text-[#A3E635] text-xs sm:text-sm font-extrabold flex items-center justify-center gap-2 transition-all disabled:opacity-40"
            >
              <ShoppingCart className="w-4 h-4" />
              Review & Add to Basket ({selectedLines.length} items · {formatINR(subtotal)})
            </button>
          </div>
        ) : (
          <div className="space-y-2.5">
            <div className="flex items-center justify-between text-xs font-bold text-[#10271F]">
              <span className="flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-[#1B4D3E]" />
                Confirm Adding {selectedLines.length} Verified Items
              </span>
              <span className="text-sm font-extrabold">{formatINR(subtotal)}</span>
            </div>
            <p className="text-[11px] text-gray-600">
              All items were verified against live catalogue stock and prices ({proposalId || 'draft'}). Cart updates only after you confirm.
            </p>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setReviewOpen(false)}
                className="py-2.5 rounded-xl border border-gray-300 text-gray-700 text-xs font-bold hover:bg-gray-50"
              >
                Edit Selection
              </button>
              <button
                type="button"
                disabled={confirming || selectedLines.length === 0}
                onClick={async () => {
                  await onConfirmProposal();
                  setReviewOpen(false);
                }}
                className="py-2.5 rounded-xl bg-[#A3E635] hover:bg-lime-400 text-[#10271F] text-xs font-extrabold flex items-center justify-center gap-1.5 disabled:opacity-50"
              >
                <Check className="w-4 h-4" />
                {confirming ? 'Adding...' : 'Confirm & Add'}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};
