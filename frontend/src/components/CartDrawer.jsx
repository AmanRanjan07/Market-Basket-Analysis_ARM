import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { X, Trash2, Plus, Minus, ArrowRight, ShoppingBag, Sparkles, CheckCircle2, Sliders } from 'lucide-react';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../api/client';
import { formatINR } from '../utils/currency';
import { RecommendationExplainPopover } from './RecommendationExplainPopover';

export const CartDrawer = () => {
  const { cart, isCartOpen, setIsCartOpen, updateQuantity, removeFromCart, clearCart, addToCart } = useCart();
  const { user } = useAuth();
  const [demoData, setDemoData] = useState(null);
  const [profiles, setProfiles] = useState([]);
  const [profileKey, setProfileKey] = useState(user ? 'MY_ACCOUNT' : 'DEMO_NEW');
  const [recTab, setRecTab] = useState('enhanced');
  const [analystMode, setAnalystMode] = useState(false);
  const [simBusy, setSimBusy] = useState(false);
  const [simReceipt, setSimReceipt] = useState(null);
  const [recUnavailable, setRecUnavailable] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    setProfileKey(user ? 'MY_ACCOUNT' : 'DEMO_NEW');
  }, [user]);

  useEffect(() => {
    if (!isCartOpen) return;
    apiClient
      .get('/demo/profiles')
      .then((res) => {
        if (res.data?.success && Array.isArray(res.data.data)) {
          setProfiles(res.data.data);
        }
      })
      .catch(() => {});
  }, [isCartOpen, simReceipt]);

  const fetchDemoRecs = async (overrideProfile) => {
    if (!cart || !cart.items || cart.items.length === 0) {
      setDemoData(null);
      setRecUnavailable(false);
      return;
    }
    try {
      setRecUnavailable(false);
      const productIds = cart.items.map((i) => i.product.id);
      const res = await apiClient.post('/demo/recommendations', {
        cartProductIds: productIds,
        demoProfileKey: overrideProfile || profileKey,
        analystMode,
        limit: 6,
      });
      if (res.data?.success && res.data?.data) {
        setDemoData(res.data.data);
      }
    } catch {
      setRecUnavailable(true);
      setDemoData(null);
    }
  };

  const handleSimulateDemoPurchase = async () => {
    if (!user || !cart?.items?.length) return;
    setSimBusy(true);
    try {
      const items = cart.items.map((i) => ({ productId: i.product.id, quantity: i.quantity }));
      const res = await apiClient.post('/demo/simulate-purchase', {
        items,
        demoProfileKey: profileKey,
        idempotencyKey: `ui-demo-${Date.now()}`,
      });
      if (res.data?.success) {
        setSimReceipt(res.data.data);
        await fetchDemoRecs(profileKey);
      }
    } finally {
      setSimBusy(false);
    }
  };

  // Lock background scroll & enable Escape dismissal when CartDrawer is open
  useEffect(() => {
    if (!isCartOpen) return undefined;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKey = (e) => {
      if (e.key === 'Escape') setIsCartOpen(false);
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener('keydown', onKey);
    };
  }, [isCartOpen, setIsCartOpen]);

  // Load Smart Basket Pairings & Demo MBA Intelligence strictly excluding items already in the cart
  useEffect(() => {
    if (isCartOpen) {
      fetchDemoRecs();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cart?.items, isCartOpen, profileKey, analystMode]);

  if (!isCartOpen) return null;

  const itemCount = cart?.totalItemCount || 0;
  const itemLabel = itemCount === 1 ? '1 item' : `${itemCount} items`;

  return (
    <div
      className="fixed inset-0 z-50 overflow-hidden"
      role="dialog"
      aria-modal="true"
      aria-label="Shopping Basket"
    >
      <div
        className="absolute inset-0 bg-brand-900/45 backdrop-blur-xs transition-opacity"
        onClick={() => setIsCartOpen(false)}
      />

      <div className="fixed inset-y-0 right-0 max-w-full flex pl-4 sm:pl-10">
        <div className="w-full max-w-md bg-white shadow-drawer flex flex-col min-w-0">
          {/* Header */}
          <div className="px-5 py-4 border-b border-slateborder flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <ShoppingBag className="w-5 h-5 text-brand-800" />
              <h2 className="text-base font-extrabold text-charcoal">Your Shopping Basket</h2>
              <span className="text-xs font-bold bg-brand-50 text-brand-800 border border-brand-200 px-2.5 py-0.5 rounded-full">
                {itemLabel}
              </span>
            </div>
            <button
              type="button"
              onClick={() => setIsCartOpen(false)}
              aria-label="Close shopping basket"
              className="p-2 rounded-xl text-gray-500 hover:text-charcoal hover:bg-ivory transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Scrollable Body */}
          <div className="flex-1 overflow-y-auto p-4 sm:p-5 space-y-4">
            {!cart || cart.items.length === 0 ? (
              <div className="py-16 text-center space-y-3">
                <div className="w-16 h-16 rounded-2xl bg-ivory border border-slateborder flex items-center justify-center text-gray-400 mx-auto">
                  <ShoppingBag className="w-8 h-8" />
                </div>
                <h3 className="text-base font-extrabold text-charcoal">Your basket is empty</h3>
                <p className="text-xs text-gray-600 max-w-xs mx-auto leading-relaxed">
                  Browse packaged groceries across 10 aisles or open the Meal Assistant to build a basket.
                </p>
                <button
                  type="button"
                  onClick={() => {
                    setIsCartOpen(false);
                    navigate('/catalogue');
                  }}
                  className="px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800 transition-colors"
                >
                  Browse Catalogue
                </button>
              </div>
            ) : (
              <>
                <div className="flex items-center justify-between pb-1">
                  <span className="text-xs font-bold text-gray-500 uppercase tracking-wider">Basket Items</span>
                  <button
                    type="button"
                    onClick={clearCart}
                    className="text-xs text-red-600 hover:text-red-800 flex items-center gap-1 font-semibold"
                  >
                    <Trash2 className="w-3.5 h-3.5" /> Clear Basket
                  </button>
                </div>

                {cart.items.map((item) => {
                  const shortTitle = item.product.name?.split(' — ')[0] || item.product.name;
                  return (
                    <div
                      key={item.id}
                      className="flex items-center gap-3 p-3 rounded-2xl border border-slateborder bg-white shadow-card"
                    >
                      <img
                        src={item.product.imageUrl || '/images/products/placeholder.svg'}
                        alt={item.product.name}
                        width={56}
                        height={56}
                        onError={(e) => {
                          e.currentTarget.onerror = null;
                          e.currentTarget.src = '/images/products/placeholder.svg';
                        }}
                        className="w-14 h-14 object-contain rounded-xl bg-ivory border border-gray-100 flex-shrink-0 p-1"
                      />

                      <div className="flex-1 min-w-0">
                        <h4 className="text-xs font-bold text-charcoal truncate">{shortTitle}</h4>
                        <p className="text-[11px] text-gray-600 font-medium">{item.product.unit}</p>
                        <p className="text-xs font-extrabold text-brand-900 mt-0.5">
                          {formatINR(item.product.price)}
                        </p>
                      </div>

                      <div className="flex items-center gap-1 bg-ivory border border-slateborder rounded-xl p-1">
                        <button
                          type="button"
                          aria-label={`Decrease quantity of ${shortTitle}`}
                          onClick={() => updateQuantity(item.id, item.quantity - 1)}
                          className="w-6 h-6 rounded-lg bg-white text-charcoal flex items-center justify-center hover:bg-gray-100"
                        >
                          <Minus className="w-3 h-3" />
                        </button>
                        <span className="text-xs font-extrabold text-charcoal min-w-[16px] text-center">
                          {item.quantity}
                        </span>
                        <button
                          type="button"
                          aria-label={`Increase quantity of ${shortTitle}`}
                          onClick={() => updateQuantity(item.id, item.quantity + 1)}
                          className="w-6 h-6 rounded-lg bg-brand-900 text-white flex items-center justify-center hover:bg-brand-800"
                        >
                          <Plus className="w-3 h-3" />
                        </button>
                      </div>
                    </div>
                  );
                })}

                {/* Smart Basket MBA & Personalization Lab */}
                {cart?.items?.length > 0 && (
                  <div className="mt-6 pt-5 border-t border-slateborder space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <Sparkles className="w-4 h-4 text-brand-700" />
                        <div>
                          <h3 className="text-xs font-extrabold text-charcoal uppercase tracking-wider">
                            Basket MBA Intelligence
                          </h3>
                          <p className="text-[11px] text-gray-600">
                            Tier: <strong>{demoData?.historyTier || 'NO_HISTORY'}</strong> ({demoData?.eligibleOrdersCount ?? 0} orders)
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => setAnalystMode((v) => !v)}
                        className={`px-2 py-1 rounded-lg text-[10px] font-bold inline-flex items-center gap-1 border ${
                          analystMode
                            ? 'bg-brand-900 text-limeaccent border-brand-900'
                            : 'bg-white text-charcoal border-slateborder'
                        }`}
                      >
                        <Sliders className="w-3 h-3" /> Analyst Mode
                      </button>
                    </div>

                    {profiles.length > 0 && (
                      <select
                        aria-label="Demonstration customer profile"
                        value={profileKey}
                        onChange={(e) => {
                          setProfileKey(e.target.value);
                          setSimReceipt(null);
                        }}
                        className="w-full text-[11px] font-semibold border border-slateborder rounded-xl px-2.5 py-1.5 bg-ivory"
                      >
                        {profiles.map((p) => (
                          <option key={p.profileKey} value={p.profileKey}>
                            {p.label}
                          </option>
                        ))}
                      </select>
                    )}

                    <div className="flex flex-wrap gap-1">
                      {[
                        { id: 'enhanced', label: 'Enhanced BVS' },
                        { id: 'traditional', label: 'Traditional' },
                        { id: 'fbt', label: 'Bought Together' },
                        { id: 'personalized', label: 'Personalized' },
                        { id: 'novel', label: 'Novelty' },
                      ].map((tab) => (
                        <button
                          key={tab.id}
                          type="button"
                          onClick={() => setRecTab(tab.id)}
                          className={`px-2 py-1 rounded-lg text-[10px] font-bold ${
                            recTab === tab.id ? 'bg-brand-900 text-limeaccent' : 'bg-ivory text-gray-700'
                          }`}
                        >
                          {tab.label}
                        </button>
                      ))}
                    </div>

                    {(() => {
                      const activeList =
                        recTab === 'traditional'
                          ? demoData?.traditionalRecommendations || []
                          : recTab === 'fbt'
                          ? demoData?.frequentlyBoughtTogether || []
                          : recTab === 'personalized'
                          ? demoData?.personalizedSuggestions || []
                          : recTab === 'novel'
                          ? demoData?.novelDiscovery || []
                          : demoData?.enhancedRecommendations || [];

                      if (activeList.length === 0) {
                        return (
                          <p className="text-[11px] text-gray-600 bg-ivory border border-slateborder rounded-xl p-3">
                            {recTab === 'personalized' && (demoData?.eligibleOrdersCount ?? 0) === 0
                              ? 'Cold-Start profile (0 prior orders): personalized history unavailable; showing association & contextual picks in Enhanced BVS.'
                              : demoData?.message || 'No matching association rules for this basket.'}
                          </p>
                        );
                      }

                      return (
                        <div className="space-y-2.5">
                          {activeList.slice(0, 4).map((rec) => {
                            const shortTitle = rec.product.name?.split(' — ')[0] || rec.product.name;
                            const bd = rec.analystBreakdown;
                            return (
                              <div key={rec.product.id} className="p-3 rounded-2xl bg-ivory border border-slateborder space-y-2">
                                <div className="flex items-center justify-between gap-2.5">
                                  <div className="flex items-center gap-2.5 min-w-0">
                                    <img
                                      src={rec.product.imageUrl || '/images/products/placeholder.svg'}
                                      alt={rec.product.name}
                                      width={44}
                                      height={44}
                                      onError={(e) => {
                                        e.currentTarget.onerror = null;
                                        e.currentTarget.src = '/images/products/placeholder.svg';
                                      }}
                                      className="w-11 h-11 object-contain rounded-xl bg-white border border-gray-100 p-1 flex-shrink-0"
                                    />
                                    <div className="min-w-0">
                                      <p className="text-xs font-bold text-charcoal truncate">{shortTitle}</p>
                                      <p className="text-[11px] text-gray-600 font-semibold">
                                        {formatINR(rec.product.price)}
                                        {rec.businessValueScore100 != null && ` · BVS ${rec.businessValueScore100}`}
                                      </p>
                                    </div>
                                  </div>
                                  <button
                                    type="button"
                                    onClick={() => addToCart(rec.product.id, 1, shortTitle)}
                                    aria-label={`Add ${shortTitle} pairing to basket`}
                                    className="text-xs font-bold px-3 py-1.5 bg-brand-900 hover:bg-brand-800 text-white rounded-xl flex items-center gap-1 flex-shrink-0 transition-colors"
                                  >
                                    <Plus className="w-3 h-3 text-limeaccent" /> Add
                                  </button>
                                </div>
                                {analystMode && bd && (
                                  <div className="text-[10px] font-mono bg-white border border-slateborder rounded-lg p-2 text-charcoal space-y-0.5">
                                    <div>
                                      Rule: {rec.ruleId || '—'} · Trad #{rec.traditionalRank ?? '—'} &rarr; Enh #{rec.enhancedRank ?? '—'}
                                    </div>
                                    <div>
                                      A:{bd.componentScores?.association_strength?.toFixed(2) ?? 'N/A'} | R:{bd.componentScores?.customer_relevance?.toFixed(2) ?? 'N/A'} | P:{bd.componentScores?.profitability?.toFixed(2) ?? 'N/A'} | S:{bd.componentScores?.stability?.toFixed(2) ?? 'N/A'} | N:{bd.componentScores?.novelty?.toFixed(2) ?? 'N/A'} | T:{bd.componentScores?.temporal_relevance?.toFixed(2) ?? 'N/A'}
                                    </div>
                                  </div>
                                )}
                                <RecommendationExplainPopover rec={rec} compact />
                              </div>
                            );
                          })}
                        </div>
                      );
                    })()}
                  </div>
                )}

                {recUnavailable && (
                  <p className="text-[11px] text-gray-500 pt-2">
                    Smart Basket Pairings are temporarily unavailable; you can continue reviewing or checking out your basket normally.
                  </p>
                )}
              </>
            )}
          </div>

          {/* Footer Summary & Checkout */}
          {cart && cart.items.length > 0 && (
            <div className="p-4 sm:p-5 border-t border-slateborder bg-ivory space-y-3">
              <div className="space-y-1.5 text-xs text-gray-700">
                <div className="flex justify-between">
                  <span>Items Subtotal</span>
                  <span className="font-bold text-charcoal">{formatINR(cart.subtotal)}</span>
                </div>
                <div className="flex justify-between">
                  <span>Delivery Charges</span>
                  <span className="font-bold text-charcoal">
                    {cart.deliveryFee > 0 ? formatINR(cart.deliveryFee) : 'FREE'}
                  </span>
                </div>
                <div className="flex justify-between text-sm font-black text-charcoal pt-2 border-t border-gray-200">
                  <span>Total Amount</span>
                  <span>{formatINR(cart.totalAmount)}</span>
                </div>
              </div>

              {simReceipt && (
                <div className="bg-emerald-50 border border-emerald-200 rounded-xl p-2.5 text-[11px] text-emerald-900 space-y-0.5">
                  <div className="font-extrabold flex items-center gap-1">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Simulated Demo Purchase: {simReceipt.demoNumber}
                  </div>
                  <div>
                    Updated History: <strong>{simReceipt.updatedHistoryTier}</strong> ({simReceipt.updatedEligibleOrdersCount} orders) — recommendations refreshed!
                  </div>
                </div>
              )}

              {user ? (
                <button
                  type="button"
                  disabled={simBusy}
                  onClick={handleSimulateDemoPurchase}
                  className="w-full py-2.5 px-3 bg-emerald-50 hover:bg-emerald-100 border border-emerald-300 text-emerald-950 rounded-xl font-extrabold text-xs transition-colors disabled:opacity-50"
                >
                  {simBusy ? 'Recording Demo Purchase...' : 'Complete Demo Basket (No Payment)'}
                </button>
              ) : (
                <p className="text-[11px] text-center text-gray-600">
                  Sign in to record an isolated payment-free demo purchase and update customer history.
                </p>
              )}

              <div className="grid grid-cols-3 gap-2">
                <button
                  type="button"
                  onClick={() => setIsCartOpen(false)}
                  className="col-span-1 py-3 px-3 bg-white border border-slateborder hover:bg-gray-50 text-charcoal rounded-xl font-bold text-xs transition-colors"
                >
                  Keep Shopping
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setIsCartOpen(false);
                    navigate('/checkout');
                  }}
                  className="col-span-2 py-3 px-4 bg-brand-900 hover:bg-brand-800 text-white rounded-xl font-extrabold text-xs sm:text-sm flex items-center justify-center gap-2 transition-colors"
                >
                  <span>Proceed to Checkout</span>
                  <ArrowRight className="w-4 h-4 text-limeaccent" />
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
