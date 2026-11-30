const inrFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const inrCompactFormatter = new Intl.NumberFormat('en-IN', {
  style: 'currency',
  currency: 'INR',
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

/**
 * Format a numeric value as Indian Rupees (₹) using the en-IN locale.
 * Returns 'Unavailable' when amount is null, undefined, or non-numeric.
 */
export function formatINR(amount, { compact = false } = {}) {
  if (amount === null || amount === undefined || amount === '') {
    return 'Unavailable';
  }
  const num = Number(amount);
  if (!Number.isFinite(num)) {
    return 'Unavailable';
  }
  return compact ? inrCompactFormatter.format(num) : inrFormatter.format(num);
}
