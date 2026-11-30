import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Plus, Trash2, ShoppingCart, ArrowRight } from 'lucide-react';
import { apiClient } from '../api/client';
import { useCart } from '../context/CartContext';

export const ShoppingListsPage = () => {
  const [lists, setLists] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newListName, setNewListName] = useState('');
  const [creating, setCreating] = useState(false);
  const [confirmDeleteId, setConfirmDeleteId] = useState(null);
  const { fetchCart, setIsCartOpen, showToast } = useCart();

  const loadLists = async () => {
    setLoading(true);
    try {
      const res = await apiClient.get('/shopping-lists');
      if (res.data.success && res.data.data) {
        setLists(res.data.data);
      }
    } catch {
      showToast('Unable to load your saved shopping lists.', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadLists();
  }, []);

  const handleCreateList = async (e) => {
    e.preventDefault();
    if (!newListName.trim()) return;

    setCreating(true);
    try {
      const res = await apiClient.post('/shopping-lists', {
        name: newListName.trim(),
      });
      if (res.data.success && res.data.data) {
        setLists((prev) => [res.data.data, ...prev]);
        setNewListName('');
        showToast('Shopping list created.', 'success');
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Failed to create shopping list.', 'error');
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteList = async (listId) => {
    try {
      await apiClient.delete(`/shopping-lists/${listId}`);
      setLists((prev) => prev.filter((l) => l.id !== listId));
      setConfirmDeleteId(null);
      showToast('Shopping list removed.', 'info');
    } catch {
      showToast('Failed to delete shopping list.', 'error');
    }
  };

  const handleTransferToCart = async (listId) => {
    try {
      const res = await apiClient.post(`/shopping-lists/${listId}/transfer-to-cart`);
      if (res.data.success) {
        showToast('List items added to your shopping basket.', 'success');
        await fetchCart();
        setIsCartOpen(true);
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Failed to transfer items to basket.', 'error');
    }
  };

  if (loading) {
    return (
      <div className="max-w-5xl mx-auto py-16 space-y-6">
        <div className="h-10 w-64 bg-gray-200 rounded-xl animate-pulse" />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="h-44 bg-white rounded-3xl border border-slateborder animate-pulse" />
          <div className="h-44 bg-white rounded-3xl border border-slateborder animate-pulse" />
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-8 pb-16">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 border-b border-slateborder pb-5">
        <div>
          <h1 className="text-2xl sm:text-3xl font-black text-charcoal tracking-tight">
            Saved Shopping Lists
          </h1>
          <p className="text-xs sm:text-sm text-gray-600 mt-1">
            Organize recurring grocery lists and transfer items into your basket anytime
          </p>
        </div>

        <form onSubmit={handleCreateList} className="flex flex-col sm:flex-row gap-2 w-full md:w-auto">
          <input
            type="text"
            aria-label="New shopping list name"
            placeholder="e.g. Monthly Pantry Essentials"
            value={newListName}
            onChange={(e) => setNewListName(e.target.value)}
            className="w-full sm:w-64 px-3.5 py-2.5 text-xs rounded-xl border border-slateborder bg-white focus:outline-none focus:ring-2 focus:ring-brand-500/20"
          />
          <button
            type="submit"
            disabled={creating || !newListName.trim()}
            className="px-4 py-2.5 bg-brand-900 hover:bg-brand-800 disabled:opacity-50 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition-colors whitespace-nowrap"
          >
            <Plus className="w-4 h-4 text-limeaccent" /> Create List
          </button>
        </form>
      </div>

      {lists.length === 0 ? (
        <div className="py-16 text-center bg-white rounded-3xl border border-slateborder p-8 space-y-3 shadow-card">
          <Bookmark className="w-11 h-11 text-brand-700 mx-auto" />
          <h2 className="text-base font-extrabold text-charcoal">No saved lists yet</h2>
          <p className="text-xs text-gray-600 max-w-md mx-auto">
            Create a list above to keep track of household staples, or browse the supermarket catalogue.
          </p>
          <Link
            to="/catalogue"
            className="mt-2 inline-flex items-center gap-1.5 px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800"
          >
            Browse Catalogue <ArrowRight className="w-4 h-4 text-limeaccent" />
          </Link>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {lists.map((list) => (
            <div
              key={list.id}
              className="bg-white rounded-3xl border border-slateborder p-6 shadow-card flex flex-col justify-between space-y-4"
            >
              <div>
                <div className="flex items-center justify-between border-b border-gray-100 pb-3">
                  <div className="flex items-center gap-2 min-w-0">
                    <Bookmark className="w-4 h-4 text-brand-700 flex-shrink-0" />
                    <h3 className="text-base font-extrabold text-charcoal truncate">{list.name}</h3>
                  </div>
                  {confirmDeleteId === list.id ? (
                    <div className="flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => handleDeleteList(list.id)}
                        className="px-2 py-1 rounded-lg bg-red-600 text-white text-[11px] font-bold"
                      >
                        Confirm
                      </button>
                      <button
                        type="button"
                        onClick={() => setConfirmDeleteId(null)}
                        className="px-2 py-1 rounded-lg bg-gray-100 text-gray-700 text-[11px] font-bold"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <button
                      type="button"
                      onClick={() => setConfirmDeleteId(list.id)}
                      className="text-gray-500 hover:text-red-700 p-1.5 rounded-lg"
                      aria-label={`Delete ${list.name}`}
                      title="Delete list"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>

                <div className="pt-3 space-y-2">
                  {list.items.length === 0 ? (
                    <p className="text-xs text-gray-500 italic py-4 text-center">List is empty</p>
                  ) : (
                    list.items.map((item) => (
                      <div
                        key={item.id}
                        className="flex items-center justify-between text-xs p-2.5 rounded-xl bg-ivory border border-gray-100"
                      >
                        <span className="font-semibold text-charcoal truncate mr-2">
                          {item.product.name}
                        </span>
                        <span className="font-bold text-brand-900 flex-shrink-0">Qty: {item.quantity}</span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              {list.items.length > 0 && (
                <button
                  type="button"
                  onClick={() => handleTransferToCart(list.id)}
                  className="w-full py-2.5 bg-brand-900 hover:bg-brand-800 text-white rounded-xl text-xs font-bold flex items-center justify-center gap-2 transition-colors"
                >
                  <ShoppingCart className="w-4 h-4 text-limeaccent" /> Add List to Basket
                </button>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
