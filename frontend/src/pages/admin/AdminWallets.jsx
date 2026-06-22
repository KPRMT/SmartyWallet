import { useState } from 'react';
import { AdminApi } from '../../api/client';
import GroupSelect, { useAdminGroups } from '../../components/GroupSelect';
import { formatMoney, formatDate, shortId } from '../../utils/format';
import { PageHeader, Alert, Field, Loading, EmptyState } from '../../components/ui';

export default function AdminWallets() {
  const { groups, error: groupsError } = useAdminGroups();
  const [groupId, setGroupId] = useState('');
  const [userId, setUserId] = useState('');
  const [wallets, setWallets] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  async function search(e) {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (groupId) params.merchant_group_id = groupId;
      if (userId.trim()) params.user_id = userId.trim();
      setWallets(await AdminApi.listWallets(params));
    } catch (err) {
      setError(err.message);
      setWallets(null);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <PageHeader title="Wallet overview" subtitle="Search wallets by merchant group or user" />
      <Alert>{groupsError || error}</Alert>

      <form onSubmit={search} className="card mb-6 grid gap-4 p-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end">
        <Field label="Merchant group">
          <GroupSelect value={groupId} onChange={setGroupId} groups={groups} includeAll allLabel="Any group" />
        </Field>
        <Field label="User ID (optional)">
          <input className="input" value={userId} onChange={(e) => setUserId(e.target.value)} placeholder="UUID" />
        </Field>
        <button className="btn-primary" disabled={loading}>
          {loading ? 'Searching…' : 'Search'}
        </button>
      </form>

      {loading ? (
        <Loading />
      ) : wallets === null ? (
        <EmptyState title="Run a search" hint="Filter by group and/or user to list wallets." />
      ) : wallets.length === 0 ? (
        <EmptyState title="No wallets found" />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Wallet</th>
                  <th className="px-4 py-3">User</th>
                  <th className="px-4 py-3">Group</th>
                  <th className="px-4 py-3 text-right">Balance</th>
                  <th className="px-4 py-3">Created</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {wallets.map((w) => (
                  <tr key={w.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs text-slate-500" title={w.id}>
                      {shortId(w.id)}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500" title={w.user_id}>
                      {shortId(w.user_id)}
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-500" title={w.merchant_group_id}>
                      {shortId(w.merchant_group_id)}
                    </td>
                    <td className="px-4 py-3 text-right font-semibold text-slate-900">{formatMoney(w.balance, w.currency)}</td>
                    <td className="px-4 py-3 text-slate-500">{formatDate(w.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
