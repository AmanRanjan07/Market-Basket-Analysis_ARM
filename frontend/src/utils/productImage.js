/**
 * Authoritative Product Image Resolver for BasketIQ Storefront & Cart Views.
 * Uses SQL/backend-provided `product.imageUrl` (progressively upgraded `.webp` or `.svg` fallback).
 */
export const FALLBACK_PRODUCT_IMAGE = '/images/products/placeholder.svg';

export function getProductImageUrl(product) {
  if (!product) return FALLBACK_PRODUCT_IMAGE;
  if (product.imageUrl && typeof product.imageUrl === 'string' && product.imageUrl.trim()) {
    return product.imageUrl.trim();
  }
  if (product.sku && typeof product.sku === 'string' && product.sku.trim()) {
    return `/images/products/${product.sku.trim()}.svg`;
  }
  return FALLBACK_PRODUCT_IMAGE;
}

export function handleProductImageError(event) {
  if (!event?.currentTarget) return;
  event.currentTarget.onerror = null;
  event.currentTarget.src = FALLBACK_PRODUCT_IMAGE;
}
