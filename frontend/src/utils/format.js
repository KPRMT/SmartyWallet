// Money values arrive as JSON strings/numbers with 2 decimals. Format safely
// without losing precision via float math where avoidable.

export function formatMoney(value, currency = 'USD') {
  if (value === null || value === undefined || value === '') return '—';
  const num = typeof value === 'string' ? Number(value) : value;
  if (Number.isNaN(num)) return String(value);
  try {
    return new Intl.NumberFormat(undefined, {
      style: 'currency',
      currency: currency || 'USD',
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    }).format(num);
  } catch {
    // Unknown currency code -> fall back to plain 2-decimal display.
    return `${num.toFixed(2)} ${currency || ''}`.trim();
  }
}

export function formatPercent(fraction) {
  if (fraction === null || fraction === undefined || fraction === '') return '—';
  const num = typeof fraction === 'string' ? Number(fraction) : fraction;
  if (Number.isNaN(num)) return String(fraction);
  return `${(num * 100).toFixed(num * 100 % 1 === 0 ? 0 : 2)}%`;
}

export function formatDate(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString();
}

export function shortId(id) {
  if (!id) return '—';
  return String(id).slice(0, 8);
}
