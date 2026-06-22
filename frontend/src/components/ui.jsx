// Small shared UI primitives.

export function PageHeader({ title, subtitle, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-500">{subtitle}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </div>
  );
}

export function Alert({ type = 'error', children }) {
  if (!children) return null;
  const styles = {
    error: 'bg-rose-50 text-rose-800 ring-rose-200',
    success: 'bg-emerald-50 text-emerald-800 ring-emerald-200',
    info: 'bg-brand-50 text-brand-800 ring-brand-200',
    warning: 'bg-amber-50 text-amber-800 ring-amber-200',
  };
  return (
    <div className={`mb-4 rounded-lg px-4 py-3 text-sm font-medium ring-1 ${styles[type]}`} role="alert">
      {children}
    </div>
  );
}

export function Spinner({ className = '' }) {
  return (
    <div className={`h-6 w-6 animate-spin rounded-full border-4 border-slate-200 border-t-brand-600 ${className}`} />
  );
}

export function Loading({ label = 'Loading…' }) {
  return (
    <div className="flex items-center gap-3 py-10 text-slate-500">
      <Spinner />
      <span className="text-sm">{label}</span>
    </div>
  );
}

export function EmptyState({ title = 'Nothing here yet', hint }) {
  return (
    <div className="rounded-lg border border-dashed border-slate-300 bg-slate-50 px-6 py-10 text-center">
      <p className="font-medium text-slate-600">{title}</p>
      {hint && <p className="mt-1 text-sm text-slate-400">{hint}</p>}
    </div>
  );
}

const TXN_BADGE = {
  recharge: 'bg-emerald-100 text-emerald-700',
  spend: 'bg-rose-100 text-rose-700',
  adjustment: 'bg-amber-100 text-amber-700',
};

export function TxnBadge({ type }) {
  return <span className={`badge ${TXN_BADGE[type] || 'bg-slate-100 text-slate-700'}`}>{type}</span>;
}

export function StatusBadge({ active }) {
  return (
    <span className={`badge ${active ? 'bg-emerald-100 text-emerald-700' : 'bg-slate-200 text-slate-600'}`}>
      {active ? 'active' : 'inactive'}
    </span>
  );
}

export function Field({ label, error, children, hint }) {
  return (
    <div>
      {label && <label className="label">{label}</label>}
      {children}
      {hint && !error && <p className="mt-1 text-xs text-slate-400">{hint}</p>}
      {error && <p className="mt-1 text-xs font-medium text-rose-600">{error}</p>}
    </div>
  );
}
