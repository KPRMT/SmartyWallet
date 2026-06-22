import { useEffect, useState } from 'react';
import { AdminApi } from '../../api/client';
import GroupSelect, { useAdminGroups } from '../../components/GroupSelect';
import { formatMoney, formatDate, shortId } from '../../utils/format';
import { PageHeader, Alert, Field, Loading, EmptyState, TxnBadge } from '../../components/ui';

const LIMIT = 50;

export default function AdminTransactions() {
  const { groups, error: groupsError } = useAdminGroups();
  const [groupId, setGroupId] = useState('');
  const [stores, setStores] = useState([]);
  const [storeId, setStoreId] = useState('');
  const [page, setPage] = useState(0);
  const [txns, setTxns] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    setStoreId('');
    setStores([]);
    if (!groupId) return;
    (async () => {
      try {
        setStores(await AdminApi.listStores(groupId));
      } catch {
        /* ignore */
      }
    })();
  }, [groupId]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError('');
    (async () => {
      try {
        const params = { limit: LIMIT, offset: page * LIMIT };
        if (groupId) params.merchant_group_id = groupId;
        if (storeId) params.store_id = storeId;
        const res = await AdminApi.listTransactions(params);
        if (active) setTxns(res);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [groupId, storeId, page]);

  return (
    <div>
      <PageHeader title="Transaction reports" subtitle="System-wide transactions with filters" />
      <Alert>{groupsError || error}</Alert>

      <div className="card mb-4 grid gap-4 p-4 sm:grid-cols-2">
        <Field label="Merchant group">
          <GroupSelect
            value={groupId}
            onChange={(v) => {
              setGroupId(v);
              setPage(0);
            }}
            groups={groups}
            includeAll
            allLabel="All groups"
          />
        </Field>
        <Field label="Store (optional)">
          <select
            className="input"
            value={storeId}
            onChange={(e) => {
              setStoreId(e.target.value);
              setPage(0);
            }}
            disabled={!groupId}
          >
            <option value="">All stores</option>
            {stores.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.code})
              </option>
            ))}
          </select>
        </Field>
      </div>

      {loading ? (
        <Loading />
      ) : txns.length === 0 ? (
        <EmptyState title="No transactions" hint="No records for this filter." />
      ) : (
        <>
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
                  <tr>
                    <th className="px-4 py-3">Date</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Wallet</th>
                    <th className="px-4 py-3 text-right">Credit</th>
                    <th className="px-4 py-3 text-right">Debit</th>
                    <th className="px-4 py-3 text-right">Balance</th>
                    <th className="px-4 py-3">Reference</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {txns.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-50">
                      <td className="whitespace-nowrap px-4 py-3 text-slate-500">{formatDate(t.created_at)}</td>
                      <td className="px-4 py-3">
                        <TxnBadge type={t.type} />
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-500" title={t.wallet_id}>
                        {shortId(t.wallet_id)}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-emerald-700">
                        {Number(t.credit) > 0 ? formatMoney(t.credit) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-rose-700">
                        {Number(t.debit) > 0 ? formatMoney(t.debit) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-900">{formatMoney(t.balance_after)}</td>
                      <td className="px-4 py-3 text-slate-500" title={t.notes || ''}>
                        {t.reference || (t.notes ? <span className="italic">{t.notes}</span> : '—')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between text-sm text-slate-500">
            <span>Page {page + 1}</span>
            <div className="flex gap-2">
              <button className="btn-secondary" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
                Previous
              </button>
              <button className="btn-secondary" disabled={txns.length < LIMIT} onClick={() => setPage((p) => p + 1)}>
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
