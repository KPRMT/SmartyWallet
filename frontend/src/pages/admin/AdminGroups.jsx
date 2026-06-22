import { useEffect, useState } from 'react';
import { AdminApi } from '../../api/client';
import { useToast } from '../../components/Toast';
import { PageHeader, Alert, Field, Loading, EmptyState, StatusBadge } from '../../components/ui';

export default function AdminGroups() {
  const toast = useToast();
  const [groups, setGroups] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({ name: '', slug: '', description: '' });

  async function load() {
    setLoading(true);
    try {
      setGroups(await AdminApi.listGroups());
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
  }, []);

  const slugError = form.slug && !/^[a-zA-Z0-9_-]+$/.test(form.slug) ? 'Letters, numbers, - and _ only' : '';

  function update(e) {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
  }

  async function onSubmit(e) {
    e.preventDefault();
    if (slugError) return;
    setSubmitting(true);
    setError('');
    try {
      const payload = { name: form.name, slug: form.slug, ...(form.description ? { description: form.description } : {}) };
      await AdminApi.createGroup(payload);
      toast.success('Merchant group created');
      setForm({ name: '', slug: '', description: '' });
      load();
    } catch (err) {
      setError(err.message);
      toast.error(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div>
      <PageHeader title="Merchant groups" subtitle="Create and view merchant groups" />
      <div className="grid gap-6 lg:grid-cols-3">
        <form onSubmit={onSubmit} className="card space-y-4 p-6">
          <h3 className="text-sm font-semibold text-slate-900">New group</h3>
          <Alert>{error}</Alert>
          <Field label="Name">
            <input className="input" name="name" value={form.name} onChange={update} required />
          </Field>
          <Field label="Slug" error={slugError}>
            <input className={`input ${slugError ? 'input-error' : ''}`} name="slug" value={form.slug} onChange={update} required placeholder="my-group" />
          </Field>
          <Field label="Description (optional)">
            <textarea className="input" name="description" value={form.description} onChange={update} rows={3} />
          </Field>
          <button className="btn-primary w-full" disabled={submitting}>
            {submitting ? 'Creating…' : 'Create group'}
          </button>
        </form>

        <div className="lg:col-span-2">
          {loading ? (
            <Loading />
          ) : groups.length === 0 ? (
            <EmptyState title="No merchant groups yet" />
          ) : (
            <div className="card overflow-hidden">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Name</th>
                    <th className="px-4 py-3">Slug</th>
                    <th className="px-4 py-3">Description</th>
                    <th className="px-4 py-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {groups.map((g) => (
                    <tr key={g.id} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-medium text-slate-900">{g.name}</td>
                      <td className="px-4 py-3 text-slate-500">{g.slug}</td>
                      <td className="px-4 py-3 text-slate-500">{g.description || '—'}</td>
                      <td className="px-4 py-3">
                        <StatusBadge active={g.is_active} />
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
