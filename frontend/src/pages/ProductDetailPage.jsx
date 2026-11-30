import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  Star,
  Plus,
  Minus,
  ShoppingBag,
  Sparkles,
  MessageSquare,
  CheckCircle2,
  Package,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { useCart } from '../context/CartContext';
import { useAuth } from '../context/AuthContext';
import { ProductCard } from '../components/ProductCard';
import { RecommendationExplainPopover } from '../components/RecommendationExplainPopover';
import { formatINR } from '../utils/currency';

export const ProductDetailPage = () => {
  const { id } = useParams();
  const [product, setProduct] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [errorMsg, setErrorMsg] = useState(null);
  const [qty, setQty] = useState(1);

  const { user } = useAuth();
  const { addToCart, showToast } = useCart();
  const [rating, setRating] = useState(5);
  const [reviewText, setReviewText] = useState('');
  const [submittingReview, setSubmittingReview] = useState(false);

  useEffect(() => {
    if (!id) return;
    let mounted = true;

    const loadProductData = async () => {
      setLoading(true);
      setErrorMsg(null);
      setQty(1);
      try {
        const [prodRes, reviewsRes, recsRes] = await Promise.allSettled([
          apiClient.get(`/products/${id}`),
          apiClient.get(`/products/${id}/reviews`),
          apiClient.get(`/recommendations/products/${id}?limit=4`),
        ]);

        if (!mounted) return;
        if (prodRes.status === 'fulfilled' && prodRes.value.data.success) {
          setProduct(prodRes.value.data.data);
        } else {
          setErrorMsg('Unable to load product details.');
        }
        if (reviewsRes.status === 'fulfilled' && reviewsRes.value.data.success) {
          setReviews(reviewsRes.value.data.data || []);
        }
        if (recsRes.status === 'fulfilled' && recsRes.value.data.success) {
          setRecommendations(recsRes.value.data.data || []);
        } else {
          setRecommendations([]);
        }
      } catch (err) {
        if (mounted) setErrorMsg('Unable to load product details.');
      } finally {
        if (mounted) setLoading(false);
      }
    };

    loadProductData();
    window.scrollTo({ top: 0, behavior: 'smooth' });
    return () => {
      mounted = false;
    };
  }, [id]);

  const handleSubmitReview = async (e) => {
    e.preventDefault();
    if (!user) {
      showToast('Please sign in to submit a product review.', 'info', { label: 'Sign in', to: '/login' });
      return;
    }
    if (!id) return;

    setSubmittingReview(true);
    try {
      const res = await apiClient.post('/reviews', {
        productId: Number(id),
        rating,
        reviewText: reviewText.trim(),
      });
      if (res.data.success && res.data.data) {
        const saved = res.data.data;
        setReviews((prev) => {
          const exists = prev.some((r) => r.id === saved.id);
          return exists ? prev.map((r) => (r.id === saved.id ? saved : r)) : [saved, ...prev];
        });
        setReviewText('');
        showToast('Your review has been posted.', 'success');
      }
    } catch (err) {
      showToast(err.response?.data?.message || 'Failed to submit review.', 'error');
    } finally {
      setSubmittingReview(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-8 pb-16">
        <div className="h-4 w-48 bg-gray-200 rounded animate-pulse" />
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 bg-white rounded-3xl p-8 border border-slateborder">
          <div className="aspect-square bg-ivory rounded-2xl animate-pulse" />
          <div className="space-y-4">
            <div className="h-8 w-3/4 bg-gray-200 rounded animate-pulse" />
            <div className="h-6 w-1/3 bg-gray-200 rounded animate-pulse" />
            <div className="h-24 w-full bg-gray-100 rounded animate-pulse" />
          </div>
        </div>
      </div>
    );
  }

  if (errorMsg || !product) {
    return (
      <div className="py-20 text-center bg-white rounded-3xl border border-slateborder p-8 space-y-3">
        <Package className="w-10 h-10 text-gray-400 mx-auto" />
        <h1 className="text-xl font-extrabold text-charcoal">{errorMsg || 'Product Not Found'}</h1>
        <Link
          to="/catalogue"
          className="inline-block px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800"
        >
          Browse Supermarket Catalogue
        </Link>
      </div>
    );
  }

  const isOutOfStock = (product.stockQuantity ?? 0) <= 0;
  const displayName = product.name?.split(' — ')[0] || product.name;
  const dietaryList = (product.dietaryTags || '')
    .split(',')
    .map((s) => s.trim().replace(/_/g, ' '))
    .filter(Boolean);
  const hasAssociationRecs = recommendations.some((r) => r.isAssociationRule);

  return (
    <div className="space-y-10 pb-16">
      {/* Breadcrumbs */}
      <nav aria-label="Breadcrumb" className="text-xs text-gray-600 flex items-center gap-1.5 flex-wrap">
        <Link to="/" className="hover:text-brand-800 font-semibold">Home</Link>
        <span>/</span>
        {product.category && (
          <>
            <Link to={`/catalogue?categoryId=${product.category.id}`} className="hover:text-brand-800 font-semibold">
              {product.category.name}
            </Link>
            <span>/</span>
          </>
        )}
        <span className="text-charcoal font-bold truncate max-w-xs">{displayName}</span>
      </nav>

      {/* Main Product Showcase */}
      <section className="bg-white rounded-3xl border border-slateborder p-6 sm:p-10 shadow-card grid grid-cols-1 md:grid-cols-12 gap-8 lg:gap-12 items-start">
        {/* Product Artwork */}
        <div className="md:col-span-5 aspect-square bg-[#F7F6F1] rounded-2xl overflow-hidden border border-slateborder flex items-center justify-center p-2">
          <img
            src={product.imageUrl || '/images/products/placeholder.svg'}
            alt={product.name}
            width={512}
            height={512}
            decoding="async"
            onError={(e) => {
              e.currentTarget.onerror = null;
              e.currentTarget.src = '/images/products/placeholder.svg';
            }}
            className="w-full h-full object-contain"
          />
        </div>

        {/* Product Info & Purchase Controls */}
        <div className="md:col-span-7 flex flex-col justify-between space-y-6">
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2">
              {product.category && (
                <Link
                  to={`/catalogue?categoryId=${product.category.id}`}
                  className="text-[11px] font-extrabold uppercase tracking-wider text-brand-800 bg-brand-50 border border-brand-200 px-3 py-1 rounded-full"
                >
                  {product.category.name}
                </Link>
              )}
              {product.subcategory && (
                <span className="text-[11px] font-bold text-gray-600 bg-ivory border border-slateborder px-3 py-1 rounded-full">
                  {product.subcategory}
                </span>
              )}
            </div>

            <div className="space-y-1">
              {product.brand && (
                <p className="text-xs font-bold text-gray-600 uppercase tracking-wider">{product.brand}</p>
              )}
              <h1 className="text-2xl sm:text-3xl font-black text-charcoal leading-tight tracking-tight">
                {displayName}
              </h1>
            </div>

            {/* Genuine Reviews Summary */}
            {product.reviewCount > 0 && (
              <div className="flex items-center gap-2">
                <div className="flex items-center text-amber-500">
                  {[1, 2, 3, 4, 5].map((star) => (
                    <Star
                      key={star}
                      className={`w-4 h-4 ${
                        star <= Math.round(product.averageRating) ? 'fill-amber-500 text-amber-500' : 'text-gray-200'
                      }`}
                    />
                  ))}
                </div>
                <span className="text-xs font-bold text-charcoal">
                  {product.averageRating.toFixed(1)} · {product.reviewCount}{' '}
                  {product.reviewCount === 1 ? 'review' : 'reviews'}
                </span>
              </div>
            )}

            {/* Price & Pack Size */}
            <div className="flex flex-wrap items-baseline gap-3 pt-1">
              <span className="text-3xl font-black text-charcoal tracking-tight">
                {formatINR(product.price)}
              </span>
              {product.unit && (
                <span className="text-xs font-bold text-gray-700 bg-ivory border border-slateborder px-2.5 py-1 rounded-lg">
                  Pack size: {product.unit}
                </span>
              )}
            </div>

            {/* Verified Stock Availability */}
            <div>
              {isOutOfStock ? (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-red-50 text-red-700 border border-red-200 text-xs font-bold">
                  Currently Out of Stock
                </span>
              ) : (
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-brand-50 text-brand-800 border border-brand-200 text-xs font-bold">
                  <CheckCircle2 className="w-3.5 h-3.5 text-brand-700" />
                  In Stock ({product.stockQuantity} units available)
                </span>
              )}
            </div>

            {/* Description */}
            {product.description && (
              <p className="text-sm text-gray-700 leading-relaxed pt-1">{product.description}</p>
            )}

            {/* Dietary / Attribute Tags */}
            {dietaryList.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pt-1">
                {dietaryList.map((tag) => (
                  <span
                    key={tag}
                    className="text-[11px] font-semibold px-2.5 py-1 rounded-lg bg-ivory border border-slateborder text-gray-700"
                  >
                    {tag}
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Quantity & Add to Basket */}
          <div className="pt-5 border-t border-gray-100 flex flex-wrap items-center gap-4">
            <div className="flex items-center bg-ivory border border-slateborder rounded-2xl p-1">
              <button
                type="button"
                aria-label="Decrease quantity"
                onClick={() => setQty((q) => Math.max(1, q - 1))}
                className="w-9 h-9 rounded-xl bg-white text-charcoal flex items-center justify-center hover:bg-gray-100 font-bold"
              >
                <Minus className="w-4 h-4" />
              </button>
              <span className="px-4 text-sm font-extrabold text-charcoal min-w-[2.5rem] text-center">{qty}</span>
              <button
                type="button"
                aria-label="Increase quantity"
                onClick={() => setQty((q) => Math.min(product.stockQuantity || 99, q + 1))}
                className="w-9 h-9 rounded-xl bg-white text-charcoal flex items-center justify-center hover:bg-gray-100 font-bold"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>

            <button
              type="button"
              onClick={() => addToCart(product.id, qty, displayName)}
              disabled={isOutOfStock}
              className="flex-1 min-w-[200px] py-3.5 px-6 rounded-2xl bg-brand-900 hover:bg-brand-800 disabled:bg-gray-200 disabled:text-gray-500 text-white font-extrabold text-sm flex items-center justify-center gap-2 transition-colors shadow-xs"
            >
              <ShoppingBag className="w-4 h-4 text-limeaccent" />
              <span>Add to Basket · {formatINR(product.price * qty)}</span>
            </button>
          </div>
        </div>
      </section>

      {/* Genuine Enhanced MBA Pairings / Fallback Related Products (zero overlays on imagery!) */}
      {recommendations.length > 0 && (
        <section className="space-y-5 bg-white p-6 sm:p-8 rounded-3xl border border-slateborder shadow-card">
          <div className="flex items-start gap-3 border-b border-gray-100 pb-4">
            <div className="w-9 h-9 rounded-xl bg-brand-900 text-limeaccent flex items-center justify-center flex-shrink-0">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-lg sm:text-xl font-black text-charcoal tracking-tight">
                {hasAssociationRecs ? 'Frequently Bought Together' : 'Discover Related Products'}
              </h2>
              <p className="text-xs sm:text-sm text-gray-600 mt-0.5">
                {hasAssociationRecs
                  ? 'Ranked by Enhanced Market Basket Analysis using simulated BasketIQ training associations and shopping context.'
                  : 'Same-category catalogue suggestions shown when no association rule meets minimum support/confidence.'}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 sm:gap-5">
            {recommendations.map((rec) => (
              <ProductCard
                key={rec.product.id}
                product={rec.product}
                footerSlot={<RecommendationExplainPopover rec={rec} />}
              />
            ))}
          </div>
        </section>
      )}

      {/* Customer Reviews */}
      <section className="space-y-6 bg-white p-6 sm:p-8 rounded-3xl border border-slateborder shadow-card">
        <div className="flex items-center justify-between border-b border-gray-100 pb-4">
          <div className="flex items-center gap-2">
            <MessageSquare className="w-5 h-5 text-brand-700" />
            <h2 className="text-lg font-black text-charcoal tracking-tight">Customer Reviews</h2>
          </div>
          <span className="text-xs font-bold text-gray-600">
            {reviews.length} {reviews.length === 1 ? 'review' : 'reviews'}
          </span>
        </div>

        <form onSubmit={handleSubmitReview} className="bg-ivory p-5 rounded-2xl border border-slateborder space-y-3">
          <h3 className="text-xs font-extrabold text-charcoal uppercase tracking-wider">Write a Review</h3>

          <div className="flex items-center gap-2">
            <span className="text-xs font-bold text-gray-700">Rating:</span>
            <div className="flex gap-1">
              {[1, 2, 3, 4, 5].map((star) => (
                <button
                  key={star}
                  type="button"
                  aria-label={`Rate ${star} stars`}
                  onClick={() => setRating(star)}
                  className="p-1 text-amber-500"
                >
                  <Star className={`w-5 h-5 ${star <= rating ? 'fill-amber-500' : 'text-gray-300'}`} />
                </button>
              ))}
            </div>
          </div>

          <textarea
            aria-label="Review comment"
            value={reviewText}
            onChange={(e) => setReviewText(e.target.value)}
            rows={3}
            placeholder="Share verified feedback about product quality or packaging..."
            className="w-full p-3 text-xs rounded-xl border border-slateborder focus:outline-none focus:ring-2 focus:ring-brand-500/20 bg-white"
            required
          />

          <button
            type="submit"
            disabled={submittingReview}
            className="px-5 py-2.5 bg-brand-900 text-white rounded-xl text-xs font-bold hover:bg-brand-800 transition-colors"
          >
            {submittingReview ? 'Submitting...' : 'Post Review'}
          </button>
        </form>

        <div className="space-y-3">
          {reviews.length === 0 ? (
            <p className="text-xs text-gray-600 italic">No customer reviews submitted for this product yet.</p>
          ) : (
            reviews.map((rev) => (
              <div key={rev.id} className="p-4 rounded-2xl border border-gray-100 bg-ivory/60 space-y-1.5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-7 h-7 rounded-full bg-brand-100 text-brand-900 text-xs font-bold flex items-center justify-center">
                      {rev.userName ? rev.userName[0].toUpperCase() : 'U'}
                    </div>
                    <span className="text-xs font-bold text-charcoal">{rev.userName}</span>
                  </div>
                  <div className="flex text-amber-500">
                    {[1, 2, 3, 4, 5].map((s) => (
                      <Star key={s} className={`w-3.5 h-3.5 ${s <= rev.rating ? 'fill-amber-500' : 'text-gray-200'}`} />
                    ))}
                  </div>
                </div>
                <p className="text-xs text-gray-700 leading-relaxed">{rev.reviewText}</p>
              </div>
            ))
          )}
        </div>
      </section>
    </div>
  );
};
