import React, { useEffect, useRef, useState } from 'react';
import {
  X,
  Sparkles,
  MessageSquare,
  ChefHat,
  ArrowRight,
  RefreshCw,
  RotateCcw,
  AlertCircle,
  ShieldCheck,
} from 'lucide-react';
import { useCart } from '../context/CartContext';
import { apiClient } from '../api/client';
import { AssistantMealPlanCard } from './assistant/AssistantMealPlanCard';
import { AssistantProductResults } from './assistant/AssistantProductResults';
import { AssistantSmartAdditions } from './assistant/AssistantSmartAdditions';

const PROMPT_PILLS = [
  'Plan Paneer Butter Masala for 4 people under ₹500',
  'I already have salt, turmeric, and cooking oil',
  'Compare aged basmati rice vs sona masoori rice',
  'What healthy high-protein veg breakfast fits under ₹350?',
  'What smart additions go well with my basket?',
];

const INITIAL_ASSISTANT_MESSAGE = {
  id: 'welcome',
  role: 'assistant',
  content:
    'What are we shopping for today? Ask me to plan Indian meals from live store packs, optimize a strict ₹ budget, compare brands, or suggest Enhanced MBA basket pairings.',
};

const recalcMealPlanLocally = (plan, updatedIngredients) => {
  const subtotal = Number(
    updatedIngredients
      .filter((i) => i.selected && i.matchedProduct && i.pricePerPack != null)
      .reduce((sum, i) => sum + Number(i.pricePerPack) * Number(i.packQuantity), 0)
      .toFixed(2)
  );
  const deliveryFee = subtotal === 0 || subtotal >= 500 ? 0 : 40;
  const totalPayable = Number((subtotal + deliveryFee).toFixed(2));
  const mode = plan.budgetMode || plan.budgetBreakdown?.mode || 'strict';
  const target = plan.budget ?? plan.budgetBreakdown?.budgetTarget ?? null;
  const effective = mode === 'strict' ? totalPayable : subtotal;
  const warning = Boolean(target && effective > target);
  const diff = target ? Number(Math.max(0, effective - target).toFixed(2)) : 0;

  let status = 'NO_BUDGET_SET';
  if (target) {
    if (warning) status = 'OVER_BUDGET';
    else if (effective >= target * 0.92) status = 'NEAR_BUDGET';
    else status = 'WITHIN_BUDGET';
  }

  return {
    ...plan,
    ingredients: updatedIngredients,
    estimatedCost: subtotal,
    deliveryFee,
    totalPayableEstimate: totalPayable,
    budgetWarning: warning,
    budgetDifference: diff,
    budgetBreakdown: {
      ...(plan.budgetBreakdown || {}),
      mode,
      budgetTarget: target,
      itemsSubtotal: subtotal,
      deliveryFee,
      totalPayableEstimate: totalPayable,
      status,
      budgetWarning: warning,
      budgetDifference: diff,
    },
  };
};

export const AiAssistantDrawer = () => {
  const { cart, isAiOpen, setIsAiOpen, addBatchToCart, addToCart, showToast } = useCart();

  const [activeTab, setActiveTab] = useState('chat');
  const [sessionId, setSessionId] = useState(null);
  const [providerBadge, setProviderBadge] = useState({ mode: 'offline', label: 'Grounded Assistant' });

  // Unified Conversational Assistant state
  const [messages, setMessages] = useState([INITIAL_ASSISTANT_MESSAGE]);
  const [inputMessage, setInputMessage] = useState('');
  const [loadingChat, setLoadingChat] = useState(false);
  const [lastFailedPrompt, setLastFailedPrompt] = useState(null);

  // Structured Meal-to-Cart Builder state
  const [dishName, setDishName] = useState('Paneer Butter Masala');
  const [servings, setServings] = useState(4);
  const [budget, setBudget] = useState(500);
  const [budgetMode, setBudgetMode] = useState('strict');
  const [dietaryPref, setDietaryPref] = useState('');
  const [loadingPlan, setLoadingPlan] = useState(false);
  const [builderMealPlan, setBuilderMealPlan] = useState(null);
  const [builderSmartAdditions, setBuilderSmartAdditions] = useState([]);
  const [confirming, setConfirming] = useState(false);

  const inputRef = useRef(null);
  const triggerElementRef = useRef(null);
  const messagesEndRef = useRef(null);

  // Accessibility: focus capture/restoration, body scroll lock, Escape dismissal
  useEffect(() => {
    if (!isAiOpen) return undefined;

    triggerElementRef.current = document.activeElement;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';

    const focusTimer = setTimeout(() => {
      inputRef.current?.focus();
    }, 60);

    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        setIsAiOpen(false);
      }
    };
    window.addEventListener('keydown', onKeyDown);

    return () => {
      clearTimeout(focusTimer);
      window.removeEventListener('keydown', onKeyDown);
      document.body.style.overflow = prevOverflow;
      if (triggerElementRef.current && typeof triggerElementRef.current.focus === 'function') {
        triggerElementRef.current.focus();
      }
    };
  }, [isAiOpen, setIsAiOpen]);

  // Fetch capabilities badge when opened
  useEffect(() => {
    if (!isAiOpen) return;
    let active = true;
    apiClient
      .get('/ai/assistant/capabilities')
      .then((res) => {
        if (!active || !res.data?.success || !res.data.data) return;
        const cap = res.data.data;
        const mode = cap.configuredProviderMode || (cap.llmConfigured ? 'gemini' : 'offline');
        const label =
          mode === 'mock'
            ? 'Mock Demo Mode'
            : cap.llmConfigured && mode !== 'offline'
              ? 'Gemini Assisted'
              : 'Offline Grounded';
        setProviderBadge({ mode, label });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isAiOpen]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, loadingChat]);

  if (!isAiOpen) return null;

  const getCartSkus = () =>
    (cart?.items || [])
      .map((it) => it.product?.sku)
      .filter(Boolean);

  const updateProviderBadgeFromResponse = (data) => {
    const mode = data?.providerMode || 'offline';
    const label =
      mode === 'mock'
        ? 'Mock Demo Mode'
        : mode === 'gemini'
          ? 'Gemini Assisted'
          : data?.isFallback
            ? 'Offline Fallback'
            : 'Offline Grounded';
    setProviderBadge({ mode, label });
  };

  const sendAssistantPrompt = async (promptText) => {
    const clean = promptText.trim();
    if (!clean || loadingChat) return;

    setLastFailedPrompt(null);
    const userTurn = { id: `u_${Date.now()}`, role: 'user', content: clean };
    setMessages((prev) => [...prev, userTurn]);
    setInputMessage('');
    setLoadingChat(true);

    try {
      const res = await apiClient.post('/ai/assistant/message', {
        message: clean,
        sessionId,
        cartSkus: getCartSkus(),
      });
      const data = res.data?.data;
      if (!data) {
        throw new Error('Empty assistant response');
      }

      if (data.sessionId) setSessionId(data.sessionId);
      updateProviderBadgeFromResponse(data);

      const assistantTurn = {
        id: `a_${Date.now()}`,
        role: 'assistant',
        content: data.reply,
        intent: data.intent,
        isFallback: Boolean(data.isFallback),
        warnings: data.warnings || [],
        products: data.products || [],
        comparisonRows: data.comparisonRows || [],
        mealPlan: data.mealPlan || null,
        proposalId: data.proposal?.proposalId || null,
        smartAdditions: data.smartAdditions || [],
      };
      setMessages((prev) => [...prev, assistantTurn]);
    } catch (err) {
      setLastFailedPrompt(clean);
      setMessages((prev) => [
        ...prev,
        {
          id: `err_${Date.now()}`,
          role: 'assistant',
          isError: true,
          content:
            err.response?.data?.message ||
            'Could not reach the BasketIQ Assistant service right now. You can retry or browse active products directly.',
        },
      ]);
    } finally {
      setLoadingChat(false);
    }
  };

  const handleResetConversation = async () => {
    try {
      const res = await apiClient.post('/ai/assistant/reset', { sessionId });
      if (res.data?.data?.sessionId) {
        setSessionId(res.data.data.sessionId);
      } else {
        setSessionId(null);
      }
    } catch {
      setSessionId(null);
    }
    setMessages([INITIAL_ASSISTANT_MESSAGE]);
    setBuilderMealPlan(null);
    setBuilderSmartAdditions([]);
    setLastFailedPrompt(null);
    showToast('Started a fresh BasketIQ Assistant conversation', 'info');
  };

  const handleGenerateMealPlan = async (e) => {
    if (e) e.preventDefault();
    if (!dishName.trim() || loadingPlan) return;

    setLoadingPlan(true);
    try {
      const res = await apiClient.post('/ai/assistant/message', {
        message: `Plan ${dishName.trim()} for ${Number(servings)} people${budget ? ` under ₹${Number(budget)}` : ''}`,
        sessionId,
        servings: Number(servings),
        budget: budget !== '' ? Number(budget) : null,
        budgetMode,
        dietaryPreferences: dietaryPref ? [dietaryPref] : [],
        cartSkus: getCartSkus(),
      });
      const data = res.data?.data;
      if (data) {
        if (data.sessionId) setSessionId(data.sessionId);
        updateProviderBadgeFromResponse(data);
        setBuilderMealPlan({ ...data.mealPlan, proposalId: data.proposal?.proposalId || null });
        setBuilderSmartAdditions(data.smartAdditions || []);
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Unable to generate meal plan right now.', 'error');
    } finally {
      setLoadingPlan(false);
    }
  };

  // Generic handlers that work identically for inline chat meal cards and Meal Builder tab
  const mutateMealPlan = (setter, planIndex, mutator) => {
    if (setter === 'builder') {
      setBuilderMealPlan((prev) => (prev ? recalcMealPlanLocally(prev, mutator([...prev.ingredients])) : prev));
    } else {
      setMessages((prev) =>
        prev.map((m, idx) =>
          idx === planIndex && m.mealPlan
            ? { ...m, mealPlan: recalcMealPlanLocally(m.mealPlan, mutator([...m.mealPlan.ingredients])) }
            : m
        )
      );
    }
  };

  const handleValidateProposal = async (plan, proposalId) => {
    if (!plan) return;
    const selectedItems = plan.ingredients
      .filter((i) => i.selected && i.matchedProduct)
      .map((i) => ({
        productId: i.matchedProduct.id,
        sku: i.matchedProduct.sku,
        name: i.matchedProduct.name,
        unit: i.matchedProduct.unit,
        price: i.pricePerPack,
        quantity: i.packQuantity,
        lineTotal: i.lineCost,
        stockQuantity: i.matchedProduct.stockQuantity,
        active: true,
        selected: true,
      }));
    if (selectedItems.length === 0) return;

    try {
      const res = await apiClient.post('/ai/assistant/proposal/validate', {
        proposalId,
        items: selectedItems,
        budget: plan.budget,
        budgetMode: plan.budgetMode || 'strict',
      });
      const validated = res.data?.data;
      if (validated?.staleWarnings?.length > 0) {
        showToast(validated.staleWarnings[0], 'info');
      }
    } catch {
      // Non-blocking pre-confirm check; confirm endpoint revalidates deterministically on Spring Boot DB
    }
  };

  const handleConfirmProposal = async (plan, proposalId) => {
    if (!plan || confirming) return;
    const itemsToAdd = plan.ingredients
      .filter((i) => i.selected && i.matchedProduct)
      .map((i) => ({
        productId: i.matchedProduct.id,
        quantity: i.packQuantity,
      }));

    if (itemsToAdd.length === 0) {
      showToast('Select at least one in-stock ingredient to add.', 'error');
      return;
    }

    setConfirming(true);
    try {
      const ok = await addBatchToCart(itemsToAdd, proposalId);
      if (ok) {
        setIsAiOpen(false);
      }
    } finally {
      setConfirming(false);
    }
  };

  return (
    <div
      className="fixed inset-0 z-50 overflow-hidden"
      role="dialog"
      aria-modal="true"
      aria-labelledby="basketiq-assistant-title"
    >
      <div
        className="fixed inset-0 bg-[#10271F]/55 backdrop-blur-xs transition-opacity"
        onClick={() => setIsAiOpen(false)}
      />

      <div className="fixed inset-y-0 right-0 max-w-full flex sm:pl-10">
        <div className="w-screen sm:max-w-[540px] lg:max-w-[600px] bg-[#FAFAF5] shadow-2xl flex flex-col h-full border-l border-gray-200">
          {/* Top Brand Header */}
          <header className="px-4 sm:px-6 py-4 bg-[#10271F] text-white flex items-center justify-between gap-3">
            <div className="flex items-center gap-3 min-w-0">
              <div className="w-10 h-10 rounded-xl bg-[#A3E635] text-[#10271F] flex items-center justify-center flex-shrink-0 shadow-md">
                <Sparkles className="w-5 h-5" />
              </div>
              <div className="min-w-0">
                <div className="flex items-center gap-2 flex-wrap">
                  <h2 id="basketiq-assistant-title" className="text-base sm:text-lg font-extrabold tracking-tight truncate">
                    BasketIQ Shopping Assistant
                  </h2>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-white/10 text-[#A3E635] border border-white/15">
                    {providerBadge.label}
                  </span>
                </div>
                <p className="text-xs text-emerald-100/80 truncate">
                  What are we shopping for today? · Grounded in live 80-SKU storefront
                </p>
              </div>
            </div>

            <div className="flex items-center gap-1.5 flex-shrink-0">
              <button
                type="button"
                onClick={handleResetConversation}
                title="New Conversation"
                aria-label="New Conversation"
                className="px-2.5 py-1.5 rounded-lg bg-white/10 hover:bg-white/20 text-xs font-bold text-white flex items-center gap-1.5 transition-colors"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">New Chat</span>
              </button>
              <button
                type="button"
                onClick={() => setIsAiOpen(false)}
                aria-label="Close Shopping Assistant"
                className="p-2 rounded-full hover:bg-white/10 text-white transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
          </header>

          {/* Navigation Tabs */}
          <nav aria-label="Assistant mode switch" className="flex border-b border-gray-200 bg-white px-4 sm:px-6 gap-2">
            <button
              type="button"
              onClick={() => setActiveTab('chat')}
              className={`flex items-center gap-2 py-3 px-3 text-xs sm:text-sm font-bold border-b-2 transition-all ${
                activeTab === 'chat'
                  ? 'border-[#10271F] text-[#10271F]'
                  : 'border-transparent text-gray-500 hover:text-[#10271F]'
              }`}
            >
              <MessageSquare className="w-4 h-4" />
              Smart Assistant
            </button>
            <button
              type="button"
              onClick={() => setActiveTab('meal')}
              className={`flex items-center gap-2 py-3 px-3 text-xs sm:text-sm font-bold border-b-2 transition-all ${
                activeTab === 'meal'
                  ? 'border-[#10271F] text-[#10271F]'
                  : 'border-transparent text-gray-500 hover:text-[#10271F]'
              }`}
            >
              <ChefHat className="w-4 h-4" />
              Meal-to-Cart Builder
            </button>
          </nav>

          {/* TAB 1: CONVERSATIONAL SMART ASSISTANT */}
          {activeTab === 'chat' && (
            <div className="flex-1 flex flex-col overflow-hidden">
              <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
                {messages.map((msg, mIdx) => (
                  <div
                    key={msg.id || mIdx}
                    className={`flex flex-col gap-2.5 ${msg.role === 'user' ? 'items-end' : 'items-start'}`}
                  >
                    <div
                      className={`max-w-[90%] rounded-2xl px-4 py-3 text-xs sm:text-sm leading-relaxed shadow-xs ${
                        msg.role === 'user'
                          ? 'bg-[#10271F] text-white rounded-tr-xs'
                          : msg.isError
                            ? 'bg-red-50 border border-red-200 text-red-900 rounded-tl-xs'
                            : 'bg-white border border-gray-200 text-[#18201B] rounded-tl-xs'
                      }`}
                    >
                      <p>{msg.content}</p>
                      {msg.isError && lastFailedPrompt && (
                        <button
                          type="button"
                          onClick={() => sendAssistantPrompt(lastFailedPrompt)}
                          className="mt-2 inline-flex items-center gap-1 text-xs font-bold underline text-red-800"
                        >
                          <RefreshCw className="w-3 h-3" /> Retry request
                        </button>
                      )}
                    </div>

                    {msg.warnings && msg.warnings.length > 0 && (
                      <div className="w-full max-w-[95%] rounded-xl bg-amber-50 border border-amber-200 px-3 py-2 text-[11px] text-amber-900 flex items-start gap-2">
                        <AlertCircle className="w-3.5 h-3.5 text-amber-700 flex-shrink-0 mt-0.5" />
                        <span>{msg.warnings.join(' ')}</span>
                      </div>
                    )}

                    {(msg.products?.length > 0 || msg.comparisonRows?.length > 0) && (
                      <div className="w-full">
                        <AssistantProductResults
                          products={msg.products}
                          comparisonRows={msg.comparisonRows}
                          onAddProduct={addToCart}
                        />
                      </div>
                    )}

                    {msg.mealPlan && (
                      <div className="w-full">
                        <AssistantMealPlanCard
                          mealPlan={msg.mealPlan}
                          proposalId={msg.proposalId}
                          confirming={confirming}
                          onToggleIngredient={(idx) =>
                            mutateMealPlan('chat', mIdx, (arr) => {
                              if (arr[idx].matchStatus === 'MATCHED') {
                                arr[idx] = { ...arr[idx], selected: !arr[idx].selected };
                              }
                              return arr;
                            })
                          }
                          onUpdatePackQty={(idx, qty) =>
                            mutateMealPlan('chat', mIdx, (arr) => {
                              if (qty >= 1 && qty <= (arr[idx].matchedProduct?.stockQuantity || 20)) {
                                arr[idx] = {
                                  ...arr[idx],
                                  packQuantity: qty,
                                  lineCost: Number((arr[idx].pricePerPack * qty).toFixed(2)),
                                };
                              }
                              return arr;
                            })
                          }
                          onSwapAlternative={(idx, alt) =>
                            mutateMealPlan('chat', mIdx, (arr) => {
                              const q = Math.max(1, arr[idx].packQuantity || 1);
                              arr[idx] = {
                                ...arr[idx],
                                matchedProduct: alt,
                                pricePerPack: alt.price,
                                lineCost: Number((alt.price * q).toFixed(2)),
                                inStock: alt.stockQuantity > 0,
                                substitutionApplied: true,
                              };
                              return arr;
                            })
                          }
                          onValidateProposal={() => handleValidateProposal(msg.mealPlan, msg.proposalId)}
                          onConfirmProposal={() => handleConfirmProposal(msg.mealPlan, msg.proposalId)}
                        />
                      </div>
                    )}

                    {msg.smartAdditions?.length > 0 && (
                      <div className="w-full">
                        <AssistantSmartAdditions items={msg.smartAdditions} onAddProduct={addToCart} />
                      </div>
                    )}
                  </div>
                ))}

                {loadingChat && (
                  <div className="flex items-center gap-2 text-xs font-semibold text-[#1B4D3E]">
                    <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                    Checking live BasketIQ inventory, unit math & Enhanced MBA...
                  </div>
                )}
                <div ref={messagesEndRef} />
              </div>

              {/* Prompt Pills & Composer */}
              <div className="border-t border-gray-200 bg-white p-3 sm:p-4 space-y-2.5">
                <div className="flex items-center gap-1.5 overflow-x-auto pb-1 no-scrollbar">
                  {PROMPT_PILLS.map((pill) => (
                    <button
                      key={pill}
                      type="button"
                      disabled={loadingChat}
                      onClick={() => sendAssistantPrompt(pill)}
                      className="flex-shrink-0 text-[11px] font-semibold px-2.5 py-1.5 rounded-full border border-[#1B4D3E]/20 bg-[#FAFAF5] text-[#10271F] hover:bg-[#A3E635]/30 transition-colors"
                    >
                      {pill}
                    </button>
                  ))}
                </div>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    sendAssistantPrompt(inputMessage);
                  }}
                  className="flex gap-2"
                >
                  <input
                    ref={inputRef}
                    type="text"
                    value={inputMessage}
                    onChange={(e) => setInputMessage(e.target.value)}
                    placeholder="Ask for a meal plan, budget cut, comparison, or pairing..."
                    className="flex-1 px-4 py-2.5 rounded-full border border-gray-300 text-xs sm:text-sm text-[#18201B] focus:outline-none focus:ring-2 focus:ring-[#1B4D3E] bg-[#FAFAF5] focus:bg-white"
                  />
                  <button
                    type="submit"
                    aria-label="Send message"
                    disabled={loadingChat || !inputMessage.trim()}
                    className="px-3.5 py-2.5 rounded-full bg-[#10271F] text-[#A3E635] hover:bg-[#1B4D3E] disabled:opacity-40 transition-colors flex items-center justify-center"
                  >
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </form>
                <p className="text-[10px] text-gray-500 flex items-center gap-1">
                  <ShieldCheck className="w-3 h-3 text-[#1B4D3E]" />
                  All SKUs & ₹ totals verified against live catalogue; cart only updates after you confirm.
                </p>
              </div>
            </div>
          )}

          {/* TAB 2: STRUCTURED MEAL-TO-CART BUILDER */}
          {activeTab === 'meal' && (
            <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-5">
              <form
                onSubmit={handleGenerateMealPlan}
                className="rounded-2xl border border-[#1B4D3E]/20 bg-white p-4 space-y-3 shadow-xs"
              >
                <div className="flex items-center justify-between">
                  <label htmlFor="meal-dish-input" className="text-xs font-extrabold uppercase tracking-wider text-[#10271F] flex items-center gap-1.5">
                    <ChefHat className="w-4 h-4 text-[#1B4D3E]" /> Dish or Multi-Meal Request
                  </label>
                  <span className="text-[11px] font-semibold text-[#1B4D3E]">Live SKU & pack math</span>
                </div>

                <input
                  id="meal-dish-input"
                  type="text"
                  value={dishName}
                  onChange={(e) => setDishName(e.target.value)}
                  placeholder="e.g. Paneer Butter Masala and Dal Tadka"
                  className="w-full px-3.5 py-2.5 rounded-xl border border-gray-300 text-sm text-[#18201B] focus:outline-none focus:ring-2 focus:ring-[#1B4D3E]"
                />

                <div className="flex flex-wrap gap-1.5">
                  {['Paneer Butter Masala', 'Dal Tadka', 'Vegetable Biryani', 'Rajma Chawal', 'Poha Breakfast'].map((dish) => (
                    <button
                      key={dish}
                      type="button"
                      onClick={() => setDishName(dish)}
                      className={`text-[11px] font-bold px-2.5 py-1 rounded-full border transition-colors ${
                        dishName.toLowerCase() === dish.toLowerCase()
                          ? 'bg-[#10271F] text-[#A3E635] border-[#10271F]'
                          : 'bg-[#FAFAF5] text-[#10271F] border-gray-200 hover:bg-gray-100'
                      }`}
                    >
                      {dish}
                    </button>
                  ))}
                </div>

                <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5 pt-1">
                  <div>
                    <label htmlFor="meal-servings" className="text-[11px] font-bold text-gray-700 block mb-1">Servings</label>
                    <select
                      id="meal-servings"
                      value={servings}
                      onChange={(e) => setServings(Number(e.target.value))}
                      className="w-full px-2.5 py-2 rounded-xl border border-gray-300 text-xs font-bold bg-white"
                    >
                      {[1, 2, 3, 4, 5, 6, 8].map((n) => (
                        <option key={n} value={n}>{n} {n === 1 ? 'Person' : 'People'}</option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label htmlFor="meal-budget" className="text-[11px] font-bold text-gray-700 block mb-1">Budget (₹)</label>
                    <input
                      id="meal-budget"
                      type="number"
                      min="50"
                      value={budget}
                      onChange={(e) => setBudget(e.target.value === '' ? '' : Number(e.target.value))}
                      className="w-full px-2.5 py-2 rounded-xl border border-gray-300 text-xs font-bold bg-white"
                    />
                  </div>

                  <div>
                    <label htmlFor="meal-budget-mode" className="text-[11px] font-bold text-gray-700 block mb-1">Mode</label>
                    <select
                      id="meal-budget-mode"
                      value={budgetMode}
                      onChange={(e) => setBudgetMode(e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl border border-gray-300 text-xs font-bold bg-white"
                    >
                      <option value="strict">Strict (incl. delivery)</option>
                      <option value="flexible">Flexible (+10%)</option>
                    </select>
                  </div>

                  <div>
                    <label htmlFor="meal-diet" className="text-[11px] font-bold text-gray-700 block mb-1">Diet</label>
                    <select
                      id="meal-diet"
                      value={dietaryPref}
                      onChange={(e) => setDietaryPref(e.target.value)}
                      className="w-full px-2.5 py-2 rounded-xl border border-gray-300 text-xs font-bold bg-white"
                    >
                      <option value="">Standard</option>
                      <option value="vegetarian">Vegetarian</option>
                      <option value="gluten_free">Gluten-Free</option>
                    </select>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={loadingPlan}
                  className="w-full py-2.5 rounded-xl bg-[#10271F] hover:bg-[#1B4D3E] text-[#A3E635] text-xs font-extrabold flex items-center justify-center gap-2 transition-all"
                >
                  {loadingPlan ? (
                    <>
                      <RefreshCw className="w-4 h-4 animate-spin" /> Matching Store SKUs & Calculating Packs...
                    </>
                  ) : (
                    <>
                      <Sparkles className="w-4 h-4" /> Build Grounded Shopping Plan
                    </>
                  )}
                </button>
              </form>

              {builderMealPlan && (
                <AssistantMealPlanCard
                  mealPlan={builderMealPlan}
                  proposalId={builderMealPlan.proposalId}
                  confirming={confirming}
                  onToggleIngredient={(idx) =>
                    mutateMealPlan('builder', null, (arr) => {
                      if (arr[idx].matchStatus === 'MATCHED') {
                        arr[idx] = { ...arr[idx], selected: !arr[idx].selected };
                      }
                      return arr;
                    })
                  }
                  onUpdatePackQty={(idx, qty) =>
                    mutateMealPlan('builder', null, (arr) => {
                      if (qty >= 1 && qty <= (arr[idx].matchedProduct?.stockQuantity || 20)) {
                        arr[idx] = {
                          ...arr[idx],
                          packQuantity: qty,
                          lineCost: Number((arr[idx].pricePerPack * qty).toFixed(2)),
                        };
                      }
                      return arr;
                    })
                  }
                  onSwapAlternative={(idx, alt) =>
                    mutateMealPlan('builder', null, (arr) => {
                      const q = Math.max(1, arr[idx].packQuantity || 1);
                      arr[idx] = {
                        ...arr[idx],
                        matchedProduct: alt,
                        pricePerPack: alt.price,
                        lineCost: Number((alt.price * q).toFixed(2)),
                        inStock: alt.stockQuantity > 0,
                        substitutionApplied: true,
                      };
                      return arr;
                    })
                  }
                  onValidateProposal={() => handleValidateProposal(builderMealPlan, builderMealPlan.proposalId)}
                  onConfirmProposal={() => handleConfirmProposal(builderMealPlan, builderMealPlan.proposalId)}
                />
              )}

              {builderSmartAdditions.length > 0 && (
                <AssistantSmartAdditions items={builderSmartAdditions} onAddProduct={addToCart} />
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
