import { useState } from 'react';
import { AdminApi } from '../../api/client';
import { useToast } from '../../components/Toast';
import GroupSelect, { useAdminGroups } from '../../components/GroupSelect';
import { formatMoney } from '../../utils/format';
import { PageHeader, Alert, Field } from '../../components/ui';

export default function AdminAdjust() {
  const toast = useToast();
  const { groups, error: groupsError } = useAdminGroups();
  const [form, setForm] = useState({ user_id: '', merchant_group_id: '', amount: '', reason: '' });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const amountNum = Number(form.amount);
  const amountValid = form.amount !== '' && !Number.isNaN(amountNum) && amountNum !== 0;
  const reasonError = form.reason && form.reason.length < 3 ? 'At least 3 characters' : '';

  function update(e) {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
  }

  async function onSubmit(e) {
    e.preventDefault();
    if (!amountValid || reasonError || !form.user_id || !form.merchant_group_id) return;
    setSubmitting(true);
    setError('');
    setResult(null);
    try {
      const res = await AdminApi.adjustWallet({
        user_id: form.user_id.trim(),
        merchant_group_id: form.merchant_group_id,
        amount: amountNum,
        reason: form.reason,
      });
      setResult(res);
      toast.success(`Wallet adjusted. New balance ${formatMoney(res.new_balance)}`);
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Wallet adjustment" subtitle="Credit (positive) or debit (negative) a wallet" />
      <Alert>{groupsError}</Alert>

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={onSubmit} className="card space-y-4 p-6">
          <Alert>{error}</Alert>
          <Field label="User ID">
            <input className="input" name="user_id" value={form.user_id} onChange={update} required placeholder="UUID" />
          </Field>
          <Field label="Merchant group">
            <GroupSelect value={form.merchant_group_id} onChange={(v) => setForm((f) => ({ ...f, merchant_group_id: v }))} groups={groups} />
          </Field>
          <Field label="Amount" hint="Positive to credit, negative to debit" error={form.amount !== '' && !amountValid ? 'Enter a non-zero amount' : ''}>
            <input
              className={`input ${form.amount !== '' && !amountValid ? 'input-error' : ''}`}
              type="number"
              step="0.01"
              name="amount"
              value={form.amount}
              onChange={update}
              required
              placeholder="e.g. 50.00 or -25.00"
            />
          </Field>
          <Field label="Reason" error={reasonError}>
            <textarea
              className={`input ${reasonError ? 'input-error' : ''}`}
              name="reason"
              value={form.reason}
              onChange={update}
              rows={3}
              required
              placeholder="Goodwill credit for service issue"
            />
          </Field>
          <button className="btn-primary w-full" disabled={submitting || !amountValid || reasonError || !form.user_id || !form.merchant_group_id}>
            {submitting ? 'Adjusting…' : 'Apply adjustment'}
          </button>
        </form>

        {result && (
          <div className="card h-fit space-y-2 border-emerald-200 bg-emerald-50 p-6">
            <h3 className="text-sm font-semibold text-emerald-900">Adjustment applied</h3>
            <Row label="Wallet" value={result.wallet_id} mono />
            <Row label="Amount" value={formatMoney(result.amount)} />
            <Row label="Transaction" value={result.transaction_id} mono />
            <div className="border-t border-emerald-200 pt-2">
              <Row label="New balance" value={formatMoney(result.new_balance)} strong />
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function Row({ label, value, strong, mono }) {
  return (
    <div className="flex items-center justify-between gap-4 text-sm">
      <span className="text-slate-600">{label}</span>
      <span className={[strong ? 'text-base font-bold text-emerald-900' : 'font-semibold text-slate-900', mono ? 'truncate font-mono text-xs' : ''].join(' ')} title={mono ? value : undefined}>
        {value}
      </span>
    </div>
  );
}
