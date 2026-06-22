import { useEffect, useState } from 'react';
import { AdminApi } from '../../api/client';
import { useToast } from '../../components/Toast';
import GroupSelect, { useAdminGroups } from '../../components/GroupSelect';
import { PageHeader, Alert, Field, Loading, EmptyState, StatusBadge } from '../../components/ui';

export default function AdminStores() {
  const toast = useToast();
  const { groups, error: groupsError } = useAdminGroups();
  const [groupId, setGroupId] = useState('');
  const [stores, setStores] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ name: '', code: '', is_online: false });

  async function load(gid = groupId) {
    if (!gid) {
      setStores([]);
      return;
    }
    setLoading(true);
    try {
      setStores(await AdminApi.listStores(gid));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    setError('');
    load(groupId);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [groupId]);

  async function onSubmit(e) {
    e.preventDefault();
    if (!groupId) {
      toast.error('Select a merchant group first');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      await AdminApi.createStore({
        merchant_group_id: groupId,
        name: form.name,
        code: form.code,
        is_online: form.is_online,
      });
      toast.success('Store created');
      setForm({ name: '', code: '', is_online: false });
      load(groupId);
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Stores" subtitle="Manage stores within a merchant group" />
      <Alert>{groupsError}</Alert>

      <div className="card mb-6 p-4">
        <Field label="Merchant group">
          <GroupSelect value={groupId} onChange={setGroupId} groups={groups} />
        </Field>
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={onSubmit} className="card space-y-4 p-6">
          <h3 className="text-sm font-semibold text-slate-900">New store</h3>
          <Alert>{error}</Alert>
          <Field label="Name">
            <input className="input" value={form.name} onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))} required />
          </Field>
          <Field label="Code">
            <input className="input" value={form.code} onChange={(e) => setForm((f) => ({ ...f, code: e.target.value }))} required placeholder="STORE-01" />
          </Field>
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              className="h-4 w-4 rounded border-slate-300"
              checked={form.is_online}
              onChange={(e) => setForm((f) => ({ ...f, is_online: e.target.checked }))}
            />
            Online store
          </label>
          <button className="btn-primary w-full" disabled={submitting || !groupId}>
            {submitting ? 'Creating…' : 'Create store'}
          </button>
        </form>

        <div className="lg:col-span-2">
          {!groupId ? (
            <EmptyState title="Select a merchant group" hint="Choose a group above to view its stores." />
          ) : loading ? (
            <Loading />
          ) : stores.length === 0 ? (
            <EmptyState title="No stores yet" />
          ) : (
            <div className="card overflow-hidden">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Code</th>
                    <th className="px-4 py-3">Channel</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {stores.map((s) => (
                    <tr key={s.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-medium text-slate-900">{s.name}</td>
                      <td className="px-4 py-3 text-slate-500">{s.code}</td>
                      <td className="px-4 py-3">
                        <span className="badge bg-slate-100 text-slate-600">{s.is_online ? 'online' : 'in-store'}</span>
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge active={s.is_active} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
