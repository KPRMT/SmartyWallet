import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { WalletApi, CatalogApi } from '../api/client';
import { useToast } from '../components/Toast';
import { formatMoney, formatPercent } from '../utils/format';
import { PageHeader, Alert, Field, Loading } from '../components/ui';

export default function Recharge() {
  const location = useLocation();
  const toast = useToast();

  const [groups, setGroups] = useState([]);
  const [stores, setStores] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const [form, setForm] = useState({
    merchant_group_id: location.state?.merchant_group_id || '',
    store_id: '',
    amount_paid: '',
    reference: '',
  });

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

  // Load stores when group changes.
  useEffect(() => {
    if (!form.merchant_group_id) {
      setStores([]);
      return;
    }
    let active = true;
    (async () => {
      try {
        const s = await CatalogApi.stores(form.merchant_group_id);
        if (active) setStores(s);
      } catch (err) {
        if (active) toast.error(err.message);
      }
    })();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [form.merchant_group_id]);

  function update(e) {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value, ...(name === 'merchant_group_id' ? { store_id: '' } : {}) }));
  }

  const amountNum = Number(form.amount_paid);
  const amountValid = form.amount_paid !== '' && amountNum > 0;

  async function onSubmit(e) {
    e.preventDefault();
    if (!form.merchant_group_id || !amountValid) return;
    setError('');
    setSubmitting(true);
    setResult(null);
    try {
      const payload = {
        merchant_group_id: form.merchant_group_id,
        amount_paid: amountNum,
        ...(form.store_id ? { store_id: form.store_id } : {}),
        ...(form.reference ? { reference: form.reference } : {}),
      };
      const res = await WalletApi.recharge(payload);
      setResult(res);
      toast.success(`Recharged! New balance ${formatMoney(res.new_balance)}`);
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
      <PageHeader title="Recharge wallet" subtitle="Top up and earn bonus credit" />

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={onSubmit} className="card space-y-4 p-6 lg:col-span-2">
          <Alert>{error}</Alert>

          <Field label="Merchant group">
            <select className="input" name="merchant_group_id" value={form.merchant_group_id} onChange={update} required>
              <option value="">Select a group…</option>
              {groups.map((g) => (
                <option key={g.id} value={g.id}>
                  {g.name}
                </option>
              ))}
            </select>
          </Field>

          <Field label="Store (optional)" hint="Some bonus tiers may be store-specific">
            <select className="input" name="store_id" value={form.store_id} onChange={update} disabled={!form.merchant_group_id}>
              <option value="">— Group level —</option>
              {stores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.code})
                </option>
              ))}
            </select>
          </Field>

          <Field
            label="Amount paid"
            error={form.amount_paid !== '' && !amountValid ? 'Enter an amount greater than 0' : ''}
          >
            <input
              className={`input ${form.amount_paid !== '' && !amountValid ? 'input-error' : ''}`}
              type="number"
              name="amount_paid"
              min="0.01"
              step="0.01"
              value={form.amount_paid}
              onChange={update}
              placeholder="0.00"
              required
            />
          </Field>

          <Field label="Reference (optional)">
            <input className="input" type="text" name="reference" value={form.reference} onChange={update} placeholder="e.g. cash counter 3" />
          </Field>

          <button type="submit" className="btn-primary w-full" disabled={submitting || !amountValid || !form.merchant_group_id}>
            {submitting ? 'Processing…' : 'Recharge'}
          </button>
        </form>

        <div className="space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-semibold text-slate-900">How bonuses work</h3>
            <p className="mt-2 text-sm text-slate-500">
              Recharge bonus tiers are configured by each merchant group. The more you top up, the
              higher the bonus percentage may be. The exact bonus is computed by the server based on
              the active discount rules and applied instantly.
            </p>
          </div>

          {result && (
            <div className="card space-y-2 border-emerald-200 bg-emerald-50 p-5">
              <h3 className="text-sm font-semibold text-emerald-900">Recharge successful</h3>
              <Row label="Amount paid" value={formatMoney(result.amount_paid)} />
              <Row label="Bonus percent" value={formatPercent(result.bonus_percent)} />
              <Row label="Bonus amount" value={formatMoney(result.bonus_amount)} />
              <Row label="Wallet credit" value={formatMoney(result.wallet_credit)} />
              <div className="border-t border-emerald-200 pt-2">
                <Row label="New balance" value={formatMoney(result.new_balance)} strong />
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
