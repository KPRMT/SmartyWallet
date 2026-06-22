import { useEffect, useState } from 'react';
import { useLocation } from 'react-router-dom';
import { WalletApi, CatalogApi } from '../api/client';
import { formatMoney, formatDate, shortId } from '../utils/format';
import { PageHeader, Alert, Field, Loading, EmptyState, TxnBadge } from '../components/ui';

const LIMIT = 20;

export default function Transactions() {
  const location = useLocation();

  const [groups, setGroups] = useState([]);
  const [stores, setStores] = useState([]);
  const [groupId, setGroupId] = useState(location.state?.merchant_group_id || '');
  const [storeId, setStoreId] = useState('');
  const [page, setPage] = useState(0);

  const [data, setData] = useState({ items: [], total: 0, limit: LIMIT, offset: 0 });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        const g = await CatalogApi.groups();
        setGroups(g);
        if (!groupId && g.length === 1) setGroupId(g[0].id);
      } catch (err) {
        setError(err.message);
      }
    })();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setStoreId('');
    setStores([]);
    if (!groupId) return;
    (async () => {
      try {
        setStores(await CatalogApi.stores(groupId));
      } catch {
        /* ignore */
      }
    })();
  }, [groupId]);

  useEffect(() => {
    if (!groupId) {
      setData({ items: [], total: 0, limit: LIMIT, offset: 0 });
      return;
    }
    let active = true;
    setLoading(true);
    setError('');
    (async () => {
      try {
        const res = await WalletApi.transactions({
          merchant_group_id: groupId,
          ...(storeId ? { store_id: storeId } : {}),
          limit: LIMIT,
          offset: page * LIMIT,
        });
        if (active) setData(res);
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

  const totalPages = Math.max(1, Math.ceil(data.total / LIMIT));

  return (
    <div>
      <PageHeader title="Transaction history" subtitle="Recharges, spends, and adjustments" />

      <Alert>{error}</Alert>

      <div className="card mb-4 grid gap-4 p-4 sm:grid-cols-2">
        <Field label="Merchant group">
          <select
            className="input"
            value={groupId}
            onChange={(e) => {
              setGroupId(e.target.value);
              setPage(0);
            }}
          >
            <option value="">Select a group…</option>
            {groups.map((g) => (
              <option key={g.id} value={g.id}>
                {g.name}
              </option>
            ))}
          </select>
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

      {!groupId ? (
        <EmptyState title="Pick a merchant group" hint="Select a group above to view its transactions." />
      ) : loading ? (
        <Loading />
      ) : data.items.length === 0 ? (
        <EmptyState title="No transactions" hint="Nothing recorded for this filter yet." />
      ) : (
        <>
          <div className="card overflow-hidden">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-sm">
                <thead className="bg-slate-50">
                  <tr className="text-left text-xs uppercase tracking-wide text-slate-500">
                    <th className="px-4 py-3">Date</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3 text-right">Credit</th>
                    <th className="px-4 py-3 text-right">Debit</th>
                    <th className="px-4 py-3 text-right">Balance</th>
                    <th className="px-4 py-3">Reference</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.items.map((t) => (
                    <tr key={t.id} className="hover:bg-slate-50">
                      <td className="whitespace-nowrap px-4 py-3 text-slate-500">{formatDate(t.created_at)}</td>
                      <td className="px-4 py-3">
                        <TxnBadge type={t.type} />
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-emerald-700">
                        {Number(t.credit) > 0 ? formatMoney(t.credit) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right font-medium text-rose-700">
                        {Number(t.debit) > 0 ? formatMoney(t.debit) : '—'}
                      </td>
                      <td className="px-4 py-3 text-right font-semibold text-slate-900">
                        {formatMoney(t.balance_after)}
                      </td>
                      <td className="px-4 py-3 text-slate-500" title={t.notes || ''}>
                        {t.reference || (t.notes ? <span className="italic">{t.notes}</span> : shortId(t.id))}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="mt-4 flex items-center justify-between text-sm text-slate-500">
            <span>
              {data.total} total · page {page + 1} of {totalPages}
            </span>
            <div className="flex gap-2">
              <button className="btn-secondary" disabled={page === 0} onClick={() => setPage((p) => p - 1)}>
                Previous
              </button>
              <button
                className="btn-secondary"
                disabled={page + 1 >= totalPages}
                onClick={() => setPage((p) => p + 1)}
              >
                Next
              </button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
