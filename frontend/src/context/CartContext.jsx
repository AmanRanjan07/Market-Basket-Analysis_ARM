import React, { createContext, useContext, useState, useEffect, useCallback, useRef } from 'react';
import { apiClient } from '../api/client';
import { useAuth } from './AuthContext';

const CartContext = createContext(undefined);

export const CartProvider = ({ children }) => {
  const { user } = useAuth();
  const [cart, setCart] = useState(null);
  const [loading, setLoading] = useState(false);
  const [isCartOpen, setIsCartOpen] = useState(false);
  const [isAiOpen, setIsAiOpen] = useState(false);
  const [toast, setToast] = useState(null);
  const toastTimerRef = useRef(null);

  const dismissToast = useCallback(() => {
    if (toastTimerRef.current) {
      clearTimeout(toastTimerRef.current);
    }
    setToast(null);
  }, []);

  const showToast = useCallback((message, type = 'info', action = null) => {
    if (toastTimerRef.current) {
      clearTimeout(toastTimerRef.current);
    }
    setToast({ message, type, action, id: Date.now() });
    toastTimerRef.current = setTimeout(() => {
      setToast(null);
    }, 4200);
  }, []);

  const fetchCart = useCallback(async () => {
    if (!user) {
      setCart(null);
      return;
    }
    try {
      setLoading(true);
      const res = await apiClient.get('/cart');
      if (res.data.success && res.data.data) {
        setCart(res.data.data);
      }
    } catch (err) {
      console.error('Failed to fetch cart:', err);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    fetchCart();
  }, [fetchCart]);

  const addToCart = async (productId, quantity = 1, productLabel = null) => {
    if (!user) {
      showToast('Sign in or create an account to save items to your basket.', 'info', {
        label: 'Sign in',
        to: '/login',
      });
      return false;
    }
    try {
      const res = await apiClient.post('/cart/items', { productId, quantity });
      if (res.data.success && res.data.data) {
        setCart(res.data.data);
        showToast(
          productLabel ? `Added ${productLabel} to basket` : 'Added item to basket',
          'success',
          { label: 'View Basket', onClick: () => setIsCartOpen(true) }
        );
        return true;
      }
      return false;
    } catch (err) {
      const msg = err.response?.data?.message || 'Unable to add item to basket';
      showToast(msg, 'error');
      return false;
    }
  };

  const updateQuantity = async (itemId, quantity) => {
    try {
      const res = await apiClient.put(`/cart/items/${itemId}`, { quantity });
      if (res.data.success && res.data.data) {
        setCart(res.data.data);
        return true;
      }
      return false;
    } catch (err) {
      const msg = err.response?.data?.message || 'Failed to update quantity';
      showToast(msg, 'error');
      return false;
    }
  };

  const removeFromCart = async (itemId) => {
    try {
      const res = await apiClient.delete(`/cart/items/${itemId}`);
      if (res.data.success && res.data.data) {
        setCart(res.data.data);
        showToast('Item removed from basket', 'info');
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Failed to remove item', 'error');
    }
  };

  const clearCart = async () => {
    try {
      await apiClient.delete('/cart/clear');
      if (cart) {
        setCart({
          ...cart,
          items: [],
          totalItemCount: 0,
          subtotal: 0,
          deliveryFee: 0,
          discount: 0,
          totalAmount: 0,
        });
      }
    } catch (err) {
      console.error('Failed to clear cart:', err);
    }
  };

  const addBatchToCart = async (items, proposalId = null) => {
    if (!user) {
      showToast('Sign in to add meal plan items to your basket.', 'info', {
        label: 'Sign in',
        to: '/login',
      });
      return false;
    }
    try {
      const res = await apiClient.post('/ai/assistant/proposal/confirm', { items, proposalId });
      if (res.data.success && res.data.data) {
        setCart(res.data.data);
        showToast('Verified meal items added to your basket', 'success', {
          label: 'View Basket',
          onClick: () => setIsCartOpen(true),
        });
        return true;
      }
      return false;
    } catch (err) {
      const msg = err.response?.data?.message || 'Failed to add items to basket';
      showToast(msg, 'error');
      return false;
    }
  };

  return (
    <CartContext.Provider
      value={{
        cart,
        loading,
        isCartOpen,
        setIsCartOpen,
        isAiOpen,
        setIsAiOpen,
        toast,
        showToast,
        dismissToast,
        fetchCart,
        addToCart,
        updateQuantity,
        removeFromCart,
        clearCart,
        addBatchToCart,
      }}
    >
      {children}
    </CartContext.Provider>
  );
};

export const useCart = () => {
  const context = useContext(CartContext);
  if (!context) {
    throw new Error('useCart must be used within a CartProvider');
  }
  return context;
};
