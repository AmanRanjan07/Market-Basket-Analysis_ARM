import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Star, Plus, Minus, Check } from 'lucide-react';
import { useCart } from '../context/CartContext';
import { formatINR } from '../utils/currency';
import { getProductImageUrl, handleProductImageError } from '../utils/productImage';

export const ProductCard = ({ product, footerSlot = null, priority = false }) => {
  const { cart, addToCart, updateQuantity } = useCart();
  const [justAdded, setJustAdded] = useState(false);

  const cartItem = cart?.items?.find((item) => item.product.id === product.id);
  const inCartQty = cartItem ? cartItem.quantity : 0;
  const isOutOfStock = (product.stockQuantity ?? 0) <= 0;
  const displayName = product.name?.split(' — ')[0] || product.name;

  const handleAdd = async () => {
    const ok = await addToCart(product.id, 1, displayName);
    if (ok) {
      setJustAdded(true);
      setTimeout(() => setJustAdded(false), 1200);
    }
  };

  return (
    <article className="bg-white rounded-2xl border border-slateborder shadow-card hover:shadow-cardHover transition-all duration-200 overflow-hidden flex flex-col group">
      {/* Studio Product Artwork (no SKU overlays, no metric pills over packshot) */}
      <Link
        to={`/products/${product.id}`}
        className="block relative aspect-square bg-[#F7F6F1] overflow-hidden border-b border-gray-100"
      >
        <img
          src={getProductImageUrl(product)}
          alt={product.name}
          width={400}
          height={400}
          onError={handleProductImageError}
          className="w-full h-full object-contain p-1.5 group-hover:scale-[1.03] transition-transform duration-200"
          loading={priority ? 'eager' : 'lazy'}
          decoding="async"
        />
        {isOutOfStock && (
          <div className="absolute inset-0 bg-white/80 flex items-center justify-center">
            <span className="bg-charcoal text-white text-[11px] font-bold px-3 py-1 rounded-full uppercase tracking-wider">
              Out of Stock
            </span>
          </div>
        )}
      </Link>

      {/* Card Body */}
      <div className="p-4 flex-1 flex flex-col justify-between gap-3">
        <div className="space-y-1.5">
          {/* Subcategory / Pack Size / Genuine Rating */}
          <div className="flex items-center justify-between gap-2 text-[11px] font-semibold text-gray-600">
            <span className="truncate">
              {product.subcategory || product.category?.name || 'Groceries'}
              {product.unit ? ` · ${product.unit}` : ''}
            </span>
            {product.reviewCount > 0 && product.averageRating > 0 && (
              <span className="flex items-center gap-0.5 text-amber-700 font-bold flex-shrink-0">
                <Star className="w-3 h-3 fill-amber-500 stroke-amber-500" />
                {product.averageRating.toFixed(1)}
              </span>
            )}
          </div>

          {/* Product Name */}
          <Link
            to={`/products/${product.id}`}
            className="text-sm font-bold text-charcoal hover:text-brand-700 transition-colors line-clamp-2 leading-snug block min-h-[2.5rem]"
            title={product.name}
          >
            {displayName}
          </Link>

          {product.brand && (
            <p className="text-[11px] text-gray-500 truncate">{product.brand}</p>
          )}
        </div>

        {/* Footer Slot (e.g. Optional Recommendation Trigger/Tags Below Card) */}
        {footerSlot}

        {/* Price & Action */}
        <div className="pt-2.5 border-t border-gray-100 flex items-center justify-between gap-2">
          <div>
            <span className="text-base font-extrabold text-charcoal tracking-tight block">
              {formatINR(product.price)}
            </span>
          </div>

          {inCartQty > 0 ? (
            <div className="flex items-center gap-1 bg-brand-50 border border-brand-200 rounded-xl px-1.5 py-1">
              <button
                type="button"
                aria-label={`Decrease quantity of ${displayName}`}
                onClick={() => updateQuantity(cartItem.id, inCartQty - 1)}
                className="w-6 h-6 rounded-lg bg-white text-brand-800 flex items-center justify-center hover:bg-brand-100 transition-colors"
              >
                <Minus className="w-3 h-3" />
              </button>
              <span className="text-xs font-extrabold text-brand-900 min-w-[18px] text-center">
                {inCartQty}
              </span>
              <button
                type="button"
                aria-label={`Increase quantity of ${displayName}`}
                onClick={() => updateQuantity(cartItem.id, inCartQty + 1)}
                className="w-6 h-6 rounded-lg bg-brand-900 text-white flex items-center justify-center hover:bg-brand-800 transition-colors"
              >
                <Plus className="w-3 h-3" />
              </button>
            </div>
          ) : (
            <button
              type="button"
              onClick={handleAdd}
              disabled={isOutOfStock}
              aria-label={`Add ${displayName} to basket`}
              className={`flex items-center gap-1 px-3.5 py-2 rounded-xl text-xs font-bold transition-colors ${
                isOutOfStock
                  ? 'bg-gray-100 text-gray-400 cursor-not-allowed'
                  : justAdded
                  ? 'bg-brand-700 text-limeaccent'
                  : 'bg-brand-900 text-white hover:bg-brand-800'
              }`}
            >
              {justAdded ? (
                <>
                  <Check className="w-3.5 h-3.5" /> Added
                </>
              ) : (
                <>
                  <Plus className="w-3.5 h-3.5 text-limeaccent" /> Add
                </>
              )}
            </button>
          )}
        </div>
      </div>
    </article>
  );
};
