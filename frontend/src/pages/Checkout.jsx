import { useEffect, useMemo, useState } from 'react';
import { WalletApi, CatalogApi } from '../api/client';
import { useToast } from '../components/Toast';
import { formatMoney, formatPercent } from '../utils/format';
import { PageHeader, Alert, Field, Loading, EmptyState } from '../components/ui';

export default function Checkout() {
  const toast = useToast();

  const [groups, setGroups] = useState([]);
  const [stores, setStores] = useState([]);
  const [items, setItems] = useState([]);
  const [groupId, setGroupId] = useState('');
  const [storeId, setStoreId] = useState('');
  const [reference, setReference] = useState('');
  const [cart, setCart] = useState([]); // {key, store_item_id?, name, quantity, unit_price}
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  // Custom line item draft
  const [custom, setCustom] = useState({ name: '', quantity: '1', unit_price: '' });

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const g = await CatalogApi.groups();
        if (active) setGroups(g);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    setStoreId('');
    setStores([]);
    if (!groupId) return;
    let active = true;
    (async () => {
      try {
        const s = await CatalogApi.stores(groupId);
        if (active) setStores(s);
      } catch (err) {
        if (active) toast.error(err.message);
      }
    })();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groupId]);

  useEffect(() => {
    setItems([]);
    if (!storeId) return;
    let active = true;
    (async () => {
      try {
        const i = await CatalogApi.items(storeId);
        if (active) setItems(i);
      } catch (err) {
        if (active) toast.error(err.message);
      }
    })();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [storeId]);

  const subtotal = useMemo(
    () => cart.reduce((sum, c) => sum + Number(c.unit_price) * Number(c.quantity), 0),
    [cart]
  );

  function addCatalogItem(item) {
    setCart((c) => {
      const existing = c.find((x) => x.store_item_id === item.id);
      if (existing) {
        return c.map((x) => (x.store_item_id === item.id ? { ...x, quantity: x.quantity + 1 } : x));
      }
      return [
        ...c,
        { key: `i-${item.id}`, store_item_id: item.id, name: item.name, quantity: 1, unit_price: Number(item.price) },
      ];
    });
  }

  function addCustomItem(e) {
    e.preventDefault();
    const qty = parseInt(custom.quantity, 10);
    const price = Number(custom.unit_price);
    if (!custom.name.trim() || !(qty > 0) || !(price >= 0)) return;
    setCart((c) => [
      ...c,
      { key: `c-${Date.now()}`, name: custom.name.trim(), quantity: qty, unit_price: price },
    ]);
    setCustom({ name: '', quantity: '1', unit_price: '' });
  }

  function updateQty(key, qty) {
    const n = parseInt(qty, 10);
    setCart((c) => c.map((x) => (x.key === key ? { ...x, quantity: Number.isNaN(n) ? 1 : Math.max(1, n) } : x)));
  }

  function removeItem(key) {
    setCart((c) => c.filter((x) => x.key !== key));
  }

  async function submitSpend() {
    if (!storeId || cart.length === 0) return;
    setError('');
    setSubmitting(true);
    setResult(null);
    try {
      const payload = {
        store_id: storeId,
        items: cart.map((c) => ({
          ...(c.store_item_id ? { store_item_id: c.store_item_id } : {}),
          name: c.name,
          quantity: c.quantity,
          unit_price: c.unit_price,
        })),
        ...(reference ? { reference } : {}),
      };
      const res = await WalletApi.spend(payload);
      setResult(res);
      setCart([]);
      toast.success(`Paid ${formatMoney(res.total_charged)} · balance ${formatMoney(res.new_balance)}`);
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) return <Loading />;

  return (
    <div>
      <PageHeader title="Checkout" subtitle="Build a cart and pay from your wallet" />

      <Alert>{error}</Alert>

      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <div className="card p-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Merchant group">
                <select className="input" value={groupId} onChange={(e) => setGroupId(e.target.value)}>
                  <option value="">Select a group…</option>
                  {groups.map((g) => (
                    <option key={g.id} value={g.id}>
                      {g.name}
                    </option>
                  ))}
                </select>
              </Field>
              <Field label="Store">
                <select className="input" value={storeId} onChange={(e) => setStoreId(e.target.value)} disabled={!groupId}>
                  <option value="">Select a store…</option>
                  {stores.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.code})
                    </option>
                  ))}
                </select>
              </Field>
            </div>
          </div>

          {storeId && (
            <div className="card p-6">
              <h3 className="mb-3 text-sm font-semibold text-slate-900">Catalog items</h3>
              {items.length === 0 ? (
                <EmptyState title="No catalog items" hint="Add custom line items below instead." />
              ) : (
                <div className="grid gap-2 sm:grid-cols-2">
                  {items.map((item) => (
                    <button
                      key={item.id}
                      onClick={() => addCatalogItem(item)}
                      className="flex items-center justify-between rounded-lg border border-slate-200 px-4 py-3 text-left transition hover:border-brand-400 hover:bg-brand-50"
                    >
                      <div>
                        <p className="text-sm font-medium text-slate-900">{item.name}</p>
                        <p className="text-xs text-slate-400">{item.sku}</p>
                      </div>
                      <span className="text-sm font-semibold text-slate-700">{formatMoney(item.price)}</span>
                    </button>
                  ))}
                </div>
              )}

              <form onSubmit={addCustomItem} className="mt-5 border-t border-slate-100 pt-4">
                <h4 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-400">
                  Add custom line item
                </h4>
                <div className="grid gap-2 sm:grid-cols-[1fr_80px_110px_auto]">
                  <input
                    className="input"
                    placeholder="Item name"
                    value={custom.name}
                    onChange={(e) => setCustom((c) => ({ ...c, name: e.target.value }))}
                  />
                  <input
                    className="input"
                    type="number"
                    min="1"
                    placeholder="Qty"
                    value={custom.quantity}
                    onChange={(e) => setCustom((c) => ({ ...c, quantity: e.target.value }))}
                  />
                  <input
                    className="input"
                    type="number"
                    min="0"
                    step="0.01"
                    placeholder="Unit price"
                    value={custom.unit_price}
                    onChange={(e) => setCustom((c) => ({ ...c, unit_price: e.target.value }))}
                  />
                  <button type="submit" className="btn-secondary">
                    Add
                  </button>
                </div>
              </form>
            </div>
          )}
        </div>

        {/* Cart summary */}
        <div className="space-y-4">
          <div className="card p-5">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">Cart</h3>
            {cart.length === 0 ? (
              <p className="text-sm text-slate-400">No items added yet.</p>
            ) : (
              <ul className="space-y-3">
                {cart.map((c) => (
                  <li key={c.key} className="flex items-start justify-between gap-2">
                    <div className="min-w-0 flex-1">
                      <p className="truncate text-sm font-medium text-slate-900">{c.name}</p>
                      <p className="text-xs text-slate-400">{formatMoney(c.unit_price)} each</p>
                      <input
                        type="number"
                        min="1"
                        value={c.quantity}
                        onChange={(e) => updateQty(c.key, e.target.value)}
                        className="input mt-1 w-20 py-1 text-xs"
                      />
                    </div>
                    <div className="text-right">
                      <p className="text-sm font-semibold text-slate-900">
                        {formatMoney(Number(c.unit_price) * Number(c.quantity))}
                      </p>
                      <button onClick={() => removeItem(c.key)} className="text-xs text-rose-600 hover:underline">
                        remove
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}

            <div className="mt-4 border-t border-slate-100 pt-3">
              <div className="flex items-center justify-between text-sm">
                <span className="text-slate-600">Subtotal</span>
                <span className="font-semibold text-slate-900">{formatMoney(subtotal)}</span>
              </div>
              <p className="mt-1 text-xs text-slate-400">
                Spend discounts are applied by the server and shown on confirmation.
              </p>
            </div>

            <Field label="Reference (optional)">
              <input
                className="input mt-2"
                value={reference}
                onChange={(e) => setReference(e.target.value)}
                placeholder="e.g. invoice #123"
              />
            </Field>

            <button
              onClick={submitSpend}
              className="btn-primary mt-4 w-full"
              disabled={submitting || !storeId || cart.length === 0}
            >
              {submitting ? 'Processing…' : 'Pay from wallet'}
            </button>
          </div>

          {result && (
            <div className="card space-y-2 border-emerald-200 bg-emerald-50 p-5">
              <h3 className="text-sm font-semibold text-emerald-900">Payment successful</h3>
              <Row label="Subtotal" value={formatMoney(result.subtotal)} />
              <Row label="Discount" value={`${formatPercent(result.discount_percent)} (−${formatMoney(result.discount_amount)})`} />
              <div className="border-t border-emerald-200 pt-2">
                <Row label="Total charged" value={formatMoney(result.total_charged)} strong />
                <Row label="New balance" value={formatMoney(result.new_balance)} />
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function Row({ label, value, strong }) {
  return (
    <div className="flex items-center justify-between text-sm">
      <span className="text-slate-600">{label}</span>
      <span className={strong ? 'text-base font-bold text-emerald-900' : 'font-semibold text-slate-900'}>{value}</span>
    </div>
  );
}
