import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import {
  ShieldCheck,
  Truck,
  ArrowLeft,
  CheckCircle2,
  CreditCard,
  RefreshCw,
  AlertCircle,
  ShoppingBag,
} from 'lucide-react';
import confetti from 'canvas-confetti';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { apiClient } from '../api/client';
import { formatINR } from '../utils/currency';

export const CheckoutPage = () => {
  const { cart, fetchCart, showToast } = useCart();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [shippingAddress, setShippingAddress] = useState('');
  const [phone, setPhone] = useState('');
  const [formError, setFormError] = useState('');
  const [loading, setLoading] = useState(false);
  const [confirmedOrder, setConfirmedOrder] = useState(null);

  if (!cart || cart.items.length === 0) {
    if (confirmedOrder) {
      return (
        <div className="py-14 max-w-xl mx-auto text-center space-y-6">
          <div className="w-16 h-16 rounded-2xl bg-brand-900 text-limeaccent flex items-center justify-center mx-auto shadow-card">
            <CheckCircle2 className="w-9 h-9" />
          </div>
          <div className="space-y-2">
            <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">
              Order Confirmed
            </h1>
            <p className="text-sm text-gray-600">
              Your payment has been verified and your grocery order is confirmed.
            </p>
          </div>
          <div className="bg-white p-6 rounded-2xl border border-slateborder shadow-card text-left space-y-3 text-xs">
            <div className="flex justify-between">
              <span className="text-gray-600 font-semibold">Order Number</span>
              <span className="font-extrabold text-charcoal">{confirmedOrder.orderNumber}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-gray-600 font-semibold">Total Paid</span>
              <span className="font-extrabold text-brand-800">{formatINR(confirmedOrder.totalAmount)}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-gray-600 font-semibold">Status</span>
              <span className="font-extrabold px-2.5 py-0.5 rounded-full bg-brand-50 text-brand-800 border border-brand-200">
                {confirmedOrder.orderStatus}
              </span>
            </div>
            <div className="flex justify-between gap-4 pt-2 border-t border-gray-100">
              <span className="text-gray-600 font-semibold flex-shrink-0">Delivery Address</span>
              <span className="font-medium text-charcoal text-right">{confirmedOrder.shippingAddress}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-3 justify-center">
            <Link
              to="/orders"
              className="px-5 py-3 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800 transition-colors"
            >
              View Order History
            </Link>
            <Link
              to="/catalogue"
              className="px-5 py-3 bg-white border border-slateborder text-charcoal rounded-xl text-xs font-bold hover:bg-ivory transition-colors"
            >
              Continue Shopping
            </Link>
          </div>
        </div>
      );
    }

    return (
      <div className="py-20 text-center bg-white rounded-3xl border border-slateborder max-w-xl mx-auto p-8 space-y-3 shadow-card">
        <ShoppingBag className="w-10 h-10 text-gray-400 mx-auto" />
        <h1 className="text-xl font-extrabold text-charcoal">Your basket is empty</h1>
        <p className="text-xs text-gray-600">Add supermarket products before proceeding to checkout.</p>
        <Link
          to="/catalogue"
          className="inline-block px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800"
        >
          Browse Catalogue
        </Link>
      </div>
    );
  }

  const verifyAndFinalizePayment = async (
    internalOrderId,
    razorpayOrderId,
    razorpayPaymentId,
    razorpaySignature
  ) => {
    try {
      const verifyRes = await apiClient.post('/payments/razorpay/verify', {
        internalOrderId,
        razorpayOrderId,
        razorpayPaymentId,
        razorpaySignature,
      });

      if (verifyRes.data.success && verifyRes.data.data) {
        setConfirmedOrder(verifyRes.data.data);
        fetchCart();
        confetti({
          particleCount: 80,
          spread: 65,
          origin: { y: 0.6 },
        });
      }
    } catch (err) {
      const msg = err.response?.data?.message || 'Payment verification could not be completed.';
      setFormError(msg);
      showToast(msg, 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleCheckout = async (e) => {
    e.preventDefault();
    setFormError('');
    if (!shippingAddress.trim()) {
      setFormError('Please enter your full delivery address.');
      return;
    }
    if (!/^[0-9]{10}$/.test(phone.trim())) {
      setFormError('Please enter a valid 10-digit Indian mobile number.');
      return;
    }

    setLoading(true);
    try {
      const orderRes = await apiClient.post('/orders', {
        shippingAddress: shippingAddress.trim(),
        phone: phone.trim(),
      });

      if (!orderRes.data.success || !orderRes.data.data) {
        throw new Error('Could not create pending order.');
      }

      const orderData = orderRes.data.data;
      const razorpayOrderId = orderData.razorpayOrderId;

      let gatewayConfig = { simulationMode: false, keyId: import.meta.env.VITE_RAZORPAY_KEY_ID || '' };
      try {
        const cfgRes = await apiClient.get('/payments/razorpay/config');
        if (cfgRes.data.success && cfgRes.data.data) {
          gatewayConfig = {
            simulationMode: Boolean(cfgRes.data.data.simulationMode),
            keyId: cfgRes.data.data.keyId || gatewayConfig.keyId,
          };
        }
      } catch (_) {}

      const razorpayKeyId = gatewayConfig.keyId;

      if (!gatewayConfig.simulationMode && typeof window.Razorpay === 'undefined' && razorpayKeyId && !razorpayKeyId.startsWith('rzp_test_placeholder')) {
        await new Promise((resolve) => {
          const script = document.createElement('script');
          script.src = 'https://checkout.razorpay.com/v1/checkout.js';
          script.async = true;
          script.onload = resolve;
          script.onerror = resolve;
          document.head.appendChild(script);
        });
      }

      if (gatewayConfig.simulationMode && razorpayOrderId && razorpayOrderId.startsWith('order_sim_')) {
        const simulatedPaymentId = 'pay_sim_' + Math.random().toString(36).substring(7);
        const simulatedSignature = 'test_signature';
        await verifyAndFinalizePayment(
          orderData.id,
          razorpayOrderId,
          simulatedPaymentId,
          simulatedSignature
        );
      } else if (
        typeof window.Razorpay !== 'undefined' &&
        razorpayKeyId &&
        !razorpayKeyId.startsWith('rzp_test_placeholder')
      ) {
        const options = {
          key: razorpayKeyId,
          amount: Math.round(orderData.totalAmount * 100),
          currency: 'INR',
          name: 'BasketIQ',
          description: `Order ${orderData.orderNumber}`,
          order_id: razorpayOrderId,
          handler: async (response) => {
            await verifyAndFinalizePayment(
              orderData.id,
              response.razorpay_order_id,
              response.razorpay_payment_id,
              response.razorpay_signature
            );
          },
          modal: {
            ondismiss: () => {
              setLoading(false);
              setFormError('Payment window was closed before completion. You can retry checkout anytime.');
            },
          },
          prefill: {
            name: user?.name,
            email: user?.email,
            contact: phone,
          },
          theme: {
            color: '#10271F',
          },
        };

        const rzp = new window.Razorpay(options);
        rzp.open();
        setLoading(false);
      } else {
        throw new Error('Payment gateway script or configuration is currently unavailable.');
      }
    } catch (err) {
      const msg = err.response?.data?.message || err.message || 'Checkout could not be completed.';
      setFormError(msg);
      setLoading(false);
    }
  };

  const itemCount = cart.totalItemCount || 0;
  const itemLabel = itemCount === 1 ? '1 item' : `${itemCount} items`;

  return (
    <div className="max-w-5xl mx-auto space-y-6 pb-16">
      <Link
        to="/catalogue"
        className="inline-flex items-center gap-1.5 text-xs font-bold text-gray-600 hover:text-brand-800 transition-colors"
      >
        <ArrowLeft className="w-4 h-4" /> Continue Shopping
      </Link>

      {/* Checkout Header & Stage Sequence */}
      <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 border-b border-slateborder pb-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">Checkout &amp; Payment</h1>
          <p className="text-xs text-gray-600 mt-1">Step 1: Delivery details &rarr; Step 2: Review summary &rarr; Step 3: Payment verification</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
        {/* Delivery Details & Payment Form */}
        <form
          onSubmit={handleCheckout}
          className="lg:col-span-7 bg-white p-6 sm:p-8 rounded-3xl border border-slateborder shadow-card space-y-5"
        >
          <div className="flex items-center gap-2 border-b border-gray-100 pb-3">
            <Truck className="w-5 h-5 text-brand-700" />
            <h2 className="text-sm font-extrabold text-charcoal uppercase tracking-wider">Delivery Details</h2>
          </div>

          {formError && (
            <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-red-800 text-xs font-semibold flex items-start gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{formError}</span>
            </div>
          )}

          <div>
            <label htmlFor="checkout-address" className="text-xs font-bold text-gray-700 block mb-1.5">
              Full Delivery Address
            </label>
            <textarea
              id="checkout-address"
              rows={3}
              value={shippingAddress}
              onChange={(e) => setShippingAddress(e.target.value)}
              placeholder="House/Flat number, apartment, street, locality, city, and PIN code"
              className="w-full p-3 text-xs rounded-xl border border-slateborder bg-ivory focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              required
            />
          </div>

          <div>
            <label htmlFor="checkout-phone" className="text-xs font-bold text-gray-700 block mb-1.5">
              10-Digit Mobile Number
            </label>
            <input
              id="checkout-phone"
              type="tel"
              inputMode="numeric"
              value={phone}
              onChange={(e) => setPhone(e.target.value)}
              placeholder="e.g. 9876543210"
              className="w-full p-3 text-xs rounded-xl border border-slateborder bg-ivory focus:bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
              required
            />
          </div>

          <div className="p-4 rounded-2xl bg-brand-50 border border-brand-200 space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <span className="text-xs font-extrabold text-brand-900 flex items-center gap-2">
                <CreditCard className="w-4 h-4 text-brand-700" /> Razorpay Checkout
              </span>
              <span className="text-[10px] font-bold bg-white text-brand-800 border border-brand-200 px-2.5 py-0.5 rounded-full">
                Server-Verified Payment
              </span>
            </div>
            <p className="text-[11px] text-gray-700 leading-relaxed">
              Order totals and payment signatures are validated on the BasketIQ server prior to stock confirmation.
            </p>
          </div>

          <button
            type="submit"
            disabled={loading}
            className="w-full py-3.5 px-5 bg-brand-900 hover:bg-brand-800 disabled:opacity-60 text-white rounded-2xl font-extrabold text-sm flex items-center justify-center gap-2 transition-colors shadow-xs"
          >
            {loading ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin text-limeaccent" />
                <span>Verifying Order...</span>
              </>
            ) : (
              <>
                <ShieldCheck className="w-4 h-4 text-limeaccent" />
                <span>Confirm &amp; Pay {formatINR(cart.totalAmount)}</span>
              </>
            )}
          </button>
        </form>

        {/* Order Summary Sidebar */}
        <div className="lg:col-span-5 bg-white p-6 rounded-3xl border border-slateborder shadow-card space-y-4">
          <div className="flex items-center justify-between pb-3 border-b border-gray-100">
            <h2 className="text-xs font-extrabold text-charcoal uppercase tracking-wider">Order Summary</h2>
            <span className="text-xs font-bold text-brand-800">{itemLabel}</span>
          </div>

          <div className="space-y-3 max-h-72 overflow-y-auto pr-1">
            {cart.items.map((item) => {
              const shortTitle = item.product.name?.split(' — ')[0] || item.product.name;
              return (
                <div key={item.id} className="flex items-center justify-between gap-3 text-xs">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <img
                      src={item.product.imageUrl || '/images/products/placeholder.svg'}
                      alt={item.product.name}
                      width={40}
                      height={40}
                      className="w-10 h-10 object-contain rounded-lg bg-ivory border border-gray-100 p-0.5 flex-shrink-0"
                    />
                    <div className="min-w-0">
                      <p className="font-bold text-charcoal truncate">{shortTitle}</p>
                      <p className="text-[11px] text-gray-600">
                        Qty: {item.quantity} · {item.product.unit}
                      </p>
                    </div>
                  </div>
                  <span className="font-extrabold text-charcoal flex-shrink-0">
                    {formatINR(item.lineTotal)}
                  </span>
                </div>
              );
            })}
          </div>

          <div className="pt-3 border-t border-gray-100 space-y-2 text-xs text-gray-700">
            <div className="flex justify-between">
              <span>Items Subtotal</span>
              <span className="font-bold text-charcoal">{formatINR(cart.subtotal)}</span>
            </div>
            <div className="flex justify-between">
              <span>Delivery Fee</span>
              <span className="font-bold text-charcoal">
                {cart.deliveryFee > 0 ? formatINR(cart.deliveryFee) : 'FREE'}
              </span>
            </div>
            <div className="flex justify-between text-base font-black text-charcoal pt-2.5 border-t border-gray-200">
              <span>Order Total</span>
              <span>{formatINR(cart.totalAmount)}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
