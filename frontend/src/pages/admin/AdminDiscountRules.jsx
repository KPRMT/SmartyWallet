import { useEffect, useState } from 'react';
import { AdminApi } from '../../api/client';
import { useToast } from '../../components/Toast';
import GroupSelect, { useAdminGroups } from '../../components/GroupSelect';
import { formatMoney, formatPercent } from '../../utils/format';
import { PageHeader, Alert, Field, Loading, EmptyState, StatusBadge } from '../../components/ui';

const RULE_TYPES = [
  { value: 'recharge_bonus', label: 'Recharge bonus' },
  { value: 'spend_discount', label: 'Spend discount' },
];

export default function AdminDiscountRules() {
  const toast = useToast();
  const { groups, error: groupsError } = useAdminGroups();
  const [filterGroup, setFilterGroup] = useState('');
  const [stores, setStores] = useState([]);
  const [rules, setRules] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    merchant_group_id: '',
    store_id: '',
    rule_type: 'recharge_bonus',
    name: '',
    min_amount: '0',
    percent: '',
    priority: '0',
    is_active: true,
  });

  // stores for the form's selected group
  const [formStores, setFormStores] = useState([]);

  async function loadRules() {
    setLoading(true);
    setError('');
    try {
      setRules(await AdminApi.listRules(filterGroup ? { merchant_group_id: filterGroup } : {}));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadRules();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [filterGroup]);

  // load stores for filter group (for display) and form group
  useEffect(() => {
    if (!form.merchant_group_id) {
      setFormStores([]);
      return;
    }
    (async () => {
      try {
        setFormStores(await AdminApi.listStores(form.merchant_group_id));
      } catch {
        setFormStores([]);
      }
    })();
  }, [form.merchant_group_id]);

  const percentNum = Number(form.percent);
  const percentError = form.percent !== '' && (percentNum < 0 || percentNum > 1) ? 'Fraction between 0 and 1 (0.05 = 5%)' : '';

  function update(e) {
    const { name, value } = e.target;
    setForm((f) => ({ ...f, [name]: value, ...(name === 'merchant_group_id' ? { store_id: '' } : {}) }));
  }

  async function onSubmit(e) {
    e.preventDefault();
    if (percentError || !form.merchant_group_id) return;
    setSubmitting(true);
    setError('');
    try {
      const payload = {
        merchant_group_id: form.merchant_group_id,
        ...(form.store_id ? { store_id: form.store_id } : {}),
        rule_type: form.rule_type,
        name: form.name,
        min_amount: Number(form.min_amount || 0),
        percent: percentNum,
        priority: parseInt(form.priority || '0', 10),
        is_active: form.is_active,
      };
      await AdminApi.createRule(payload);
      toast.success('Discount rule created');
      setForm((f) => ({ ...f, name: '', percent: '', min_amount: '0', priority: '0', store_id: '' }));
      loadRules();
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Discount rules" subtitle="Recharge bonuses and spend discounts" />
      <Alert>{groupsError}</Alert>

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={onSubmit} className="card space-y-4 p-6">
          <h3 className="text-sm font-semibold text-slate-900">New rule</h3>
          <Alert>{error}</Alert>

          <Field label="Merchant group">
            <GroupSelect value={form.merchant_group_id} onChange={(v) => update({ target: { name: 'merchant_group_id', value: v } })} groups={groups} />
          </Field>

          <Field label="Store (optional)" hint="Leave empty for a group-level rule">
            <select className="input" name="store_id" value={form.store_id} onChange={update} disabled={!form.merchant_group_id}>
              <option value="">— Group level —</option>
              {formStores.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} ({s.code})
                </option>
              ))}
            </select>
          </Field>

          <Field label="Rule type">
            <select className="input" name="rule_type" value={form.rule_type} onChange={update}>
              {RULE_TYPES.map((r) => (
                <option key={r.value} value={r.value}>
                  {r.label}
                </option>
              ))}
            </select>
          </Field>

          <Field label="Name">
            <input className="input" name="name" value={form.name} onChange={update} required placeholder="e.g. Diwali 10% bonus" />
          </Field>

          <div className="grid grid-cols-2 gap-3">
            <Field label="Min amount">
              <input className="input" type="number" min="0" step="0.01" name="min_amount" value={form.min_amount} onChange={update} />
            </Field>
            <Field label="Percent (0..1)" error={percentError}>
              <input
                className={`input ${percentError ? 'input-error' : ''}`}
                type="number"
                min="0"
                max="1"
                step="0.01"
                name="percent"
                value={form.percent}
                onChange={update}
                required
                placeholder="0.05"
              />
            </Field>
          </div>

          <Field label="Priority" hint="Higher priority rules are preferred">
            <input className="input" type="number" name="priority" value={form.priority} onChange={update} />
          </Field>

          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-slate-300"
              checked={form.is_active}
              onChange={(e) => setForm((f) => ({ ...f, is_active: e.target.checked }))}
            />
            Active
          </label>

          <button className="btn-primary w-full" disabled={submitting || !form.merchant_group_id || percentError}>
            {submitting ? 'Creating…' : 'Create rule'}
          </button>
        </form>

        <div className="lg:col-span-2">
          <div className="card mb-4 p-4">
            <Field label="Filter by group">
              <GroupSelect value={filterGroup} onChange={setFilterGroup} groups={groups} includeAll />
            </Field>
          </div>

          {loading ? (
            <Loading />
          ) : rules.length === 0 ? (
            <EmptyState title="No discount rules" />
          ) : (
            <div className="card overflow-hidden">
              <div className="overflow-x-auto">
                <table className="min-w-full divide-y divide-slate-200 text-sm">
                  <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="px-4 py-3">Name</th>
                      <th className="px-4 py-3">Type</th>
                      <th className="px-4 py-3">Scope</th>
                      <th className="px-4 py-3 text-right">Min</th>
                      <th className="px-4 py-3 text-right">Percent</th>
                      <th className="px-4 py-3 text-right">Priority</th>
                      <th className="px-4 py-3">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {rules.map((r) => (
                      <tr key={r.id} className="hover:bg-slate-50">
                        <td className="px-4 py-3 font-medium text-slate-900">{r.name}</td>
                        <td className="px-4 py-3">
                          <span
                            className={`badge ${
                              r.rule_type === 'recharge_bonus' ? 'bg-emerald-100 text-emerald-700' : 'bg-brand-100 text-brand-700'
                            }`}
                          >
                            {r.rule_type}
                          </span>
                        </td>
                        <td className="px-4 py-3 text-slate-500">{r.store_id ? 'store' : 'group'}</td>
                        <td className="px-4 py-3 text-right text-slate-500">{formatMoney(r.min_amount)}</td>
                        <td className="px-4 py-3 text-right font-semibold text-slate-900">{formatPercent(r.percent)}</td>
                        <td className="px-4 py-3 text-right text-slate-500">{r.priority}</td>
                        <td className="px-4 py-3">
                          <StatusBadge active={r.is_active} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
