import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Package, RotateCcw, XCircle, Clock, CheckCircle2, ArrowRight } from 'lucide-react';
import { apiClient } from '../api/client';
import { useCart } from '../context/CartContext';
import { formatINR } from '../utils/currency';

export const OrderHistoryPage = () => {
  const [orders, setOrders] = useState([]);
  const [demoOrders, setDemoOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [confirmCancelId, setConfirmCancelId] = useState(null);
  const { fetchCart, setIsCartOpen, showToast } = useCart();

  const loadOrders = async () => {
    setLoading(true);
    try {
      const [ordRes, demoRes] = await Promise.all([
        apiClient.get('/orders?size=20'),
        apiClient.get('/demo/history').catch(() => ({ data: { success: false, data: [] } })),
      ]);
      if (ordRes.data.success && ordRes.data.data) {
        setOrders(ordRes.data.data.content || []);
      }
      if (demoRes.data?.success && Array.isArray(demoRes.data.data)) {
        setDemoOrders(demoRes.data.data);
      }
    } catch {
      showToast('Unable to fetch order history.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOrders();
  }, []);

  const handleCancelOrder = async (orderId) => {
    try {
      const res = await apiClient.post(`/orders/${orderId}/cancel`);
      if (res.data.success) {
        showToast('Order cancelled and inventory restored.', 'info');
        setConfirmCancelId(null);
        loadOrders();
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Unable to cancel order.', 'error');
    }
  };

  const handleReorder = async (orderId) => {
    try {
      const res = await apiClient.post(`/shopping-lists/reorder/${orderId}`);
      if (res.data.success) {
        showToast('Previous order items added to your basket.', 'success');
        await fetchCart();
        setIsCartOpen(true);
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Unable to reorder items.', 'error');
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case 'CONFIRMED':
        return (
          <span className="bg-brand-50 text-brand-800 border border-brand-200 px-3 py-1 rounded-full text-xs font-bold inline-flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5" /> Confirmed
          </span>
        );
      case 'DELIVERED':
        return (
          <span className="bg-emerald-50 text-emerald-800 border border-emerald-200 px-3 py-1 rounded-full text-xs font-bold inline-flex items-center gap-1">
            <CheckCircle2 className="w-3.5 h-3.5" /> Delivered
          </span>
        );
      case 'PROCESSING':
      case 'SHIPPED':
        return (
          <span className="bg-amber-50 text-amber-800 border border-amber-200 px-3 py-1 rounded-full text-xs font-bold inline-flex items-center gap-1">
            <Clock className="w-3.5 h-3.5" /> {status === 'SHIPPED' ? 'Shipped' : 'Processing'}
          </span>
        );
      case 'CANCELLED':
        return (
          <span className="bg-red-50 text-red-700 border border-red-200 px-3 py-1 rounded-full text-xs font-bold inline-flex items-center gap-1">
            <XCircle className="w-3.5 h-3.5" /> Cancelled
          </span>
        );
      default:
        return (
          <span className="bg-ivory text-gray-700 border border-slateborder px-3 py-1 rounded-full text-xs font-bold">
            {status}
          </span>
        );
    }
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto py-14 space-y-4">
        <div className="h-9 w-56 bg-gray-200 rounded-xl animate-pulse" />
        <div className="h-44 bg-white rounded-3xl border border-slateborder animate-pulse" />
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-7 pb-16">
      <div className="border-b border-slateborder pb-4">
        <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">Order History</h1>
        <p className="text-xs sm:text-sm text-gray-600 mt-1">
          Review verified purchases, check backend order statuses, or reorder past groceries in one click
        </p>
      </div>

      {demoOrders.length > 0 && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-extrabold text-charcoal uppercase tracking-wider">
              Simulated Demo Purchases (Payment-Free)
            </h2>
            <span className="text-[11px] font-semibold text-emerald-800 bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-full">
              Isolated from Real Billing
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {demoOrders.map((d) => (
              <div key={d.demoNumber} className="bg-white rounded-2xl border border-slateborder p-4 shadow-card flex items-center justify-between text-xs">
                <div>
                  <div className="font-extrabold text-charcoal">{d.demoNumber}</div>
                  <div className="text-[11px] text-gray-600">
                    Profile: {d.demoProfileKey} · {d.itemCount} item(s)
                  </div>
                </div>
                <div className="text-right">
                  <div className="font-extrabold text-brand-800">{formatINR(d.totalAmount)}</div>
                  <span className="text-[10px] font-bold text-emerald-800">{d.status}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {orders.length === 0 && demoOrders.length === 0 ? (
        <div className="py-16 text-center bg-white rounded-3xl border border-slateborder p-8 space-y-3 shadow-card">
          <Package className="w-11 h-11 text-brand-700 mx-auto" />
          <h2 className="text-base font-extrabold text-charcoal">No orders placed yet</h2>
          <p className="text-xs text-gray-600 max-w-md mx-auto">
            Explore packaged pantry staples, breakfast items, snacks, and household essentials across our catalogue.
          </p>
          <Link
            to="/catalogue"
            className="mt-2 inline-flex items-center gap-2 px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800 transition-colors"
          >
            Start Shopping <ArrowRight className="w-4 h-4 text-limeaccent" />
          </Link>
        </div>
      ) : (
        <div className="space-y-4">
          {orders.map((order) => (
            <article
              key={order.id}
              className="bg-white rounded-3xl border border-slateborder p-5 sm:p-6 shadow-card space-y-4"
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-gray-100 pb-4">
                <div>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-gray-500">Order</span>
                  <h2 className="text-sm font-extrabold text-charcoal">{order.orderNumber}</h2>
                  <p className="text-[11px] text-gray-600 mt-0.5">
                    Placed {new Date(order.createdAt).toLocaleDateString()} at{' '}
                    {new Date(order.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                  </p>
                </div>

                <div className="flex items-center gap-3">
                  {getStatusBadge(order.orderStatus)}
                  <span className="text-base font-black text-charcoal">{formatINR(order.totalAmount)}</span>
                </div>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                {order.items.map((item) => (
                  <div
                    key={item.id}
                    className="flex items-center justify-between p-2.5 rounded-xl bg-ivory border border-gray-100"
                  >
                    <span className="font-semibold text-charcoal truncate mr-2">
                      {item.productName}{' '}
                      <span className="text-gray-600 font-normal">&times; {item.quantity}</span>
                    </span>
                    <span className="font-bold text-charcoal flex-shrink-0">{formatINR(item.lineTotal)}</span>
                  </div>
                ))}
              </div>

              <div className="pt-2 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs">
                <span className="text-gray-600 truncate max-w-md">
                  Delivery Address: {order.shippingAddress}
                </span>

                <div className="flex items-center gap-2 flex-wrap">
                  {(order.orderStatus === 'CONFIRMED' || order.orderStatus === 'PENDING_PAYMENT') && (
                    confirmCancelId === order.id ? (
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleCancelOrder(order.id)}
                          className="px-3 py-2 rounded-xl bg-red-600 text-white text-xs font-bold"
                        >
                          Confirm Cancel
                        </button>
                        <button
                          type="button"
                          onClick={() => setConfirmCancelId(null)}
                          className="px-3 py-2 rounded-xl bg-gray-100 text-gray-700 text-xs font-bold"
                        >
                          Keep Order
                        </button>
                      </div>
                    ) : (
                      <button
                        type="button"
                        onClick={() => setConfirmCancelId(order.id)}
                        className="px-3.5 py-2 rounded-xl border border-red-200 text-red-700 hover:bg-red-50 font-bold transition-colors"
                      >
                        Cancel Order
                      </button>
                    )
                  )}
                  <button
                    type="button"
                    onClick={() => handleReorder(order.id)}
                    className="px-4 py-2 rounded-xl bg-brand-900 hover:bg-brand-800 text-white font-bold inline-flex items-center gap-1.5 transition-colors"
                  >
                    <RotateCcw className="w-3.5 h-3.5 text-limeaccent" /> Reorder Items
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
