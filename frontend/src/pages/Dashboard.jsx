import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { WalletApi, CatalogApi } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { formatMoney } from '../utils/format';
import { PageHeader, Alert, Loading, EmptyState } from '../components/ui';

export default function Dashboard() {
  const { user } = useAuth();
  const [wallets, setWallets] = useState([]);
  const [groups, setGroups] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    (async () => {
      try {
        const [w, g] = await Promise.all([WalletApi.list(), CatalogApi.groups()]);
        if (!active) return;
        setWallets(w);
        setGroups(Object.fromEntries(g.map((x) => [x.id, x])));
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

  const totalBalances = wallets.reduce((acc, w) => {
    const cur = w.currency || 'INR';
    acc[cur] = (acc[cur] || 0) + Number(w.balance || 0);
    return acc;
  }, {});

  return (
    <div>
      <PageHeader
        title={`Hello, ${user?.full_name?.split(' ')[0] || 'there'}`}
        subtitle="Your wallet balances across merchant groups"
        actions={
          <>
            <Link to="/recharge" className="btn-primary">
              Recharge
            </Link>
            <Link to="/checkout" className="btn-secondary">
              Checkout
            </Link>
          </>
        }
      />

      <Alert>{error}</Alert>

      {loading ? (
        <Loading />
      ) : wallets.length === 0 ? (
        <EmptyState
          title="No wallets yet"
          hint="Recharge a merchant group to create your first wallet."
        />
      ) : (
        <>
          {Object.keys(totalBalances).length > 0 && (
            <div className="mb-6 flex flex-wrap gap-4">
              {Object.entries(totalBalances).map(([cur, amt]) => (
                <div key={cur} className="card px-5 py-4">
                  <p className="text-xs font-medium uppercase tracking-wide text-slate-400">
                    Total ({cur})
                  </p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">{formatMoney(amt, cur)}</p>
                </div>
              ))}
            </div>
          )}

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {wallets.map((w) => {
              const group = groups[w.merchant_group_id];
              return (
                <div key={w.id} className="card flex flex-col justify-between p-5">
                  <div>
                    <p className="text-sm font-semibold text-slate-900">
                      {group?.name || 'Merchant group'}
                    </p>
                    {group?.slug && <p className="text-xs text-slate-400">{group.slug}</p>}
                  </div>
                  <div className="mt-4">
                    <p className="text-xs uppercase tracking-wide text-slate-400">Balance</p>
                    <p className="text-2xl font-bold text-brand-700">
                      {formatMoney(w.balance, w.currency)}
                    </p>
                  </div>
                  <div className="mt-4 flex gap-2">
                    <Link
                      to="/recharge"
                      state={{ merchant_group_id: w.merchant_group_id }}
                      className="btn-secondary flex-1 text-xs"
                    >
                      Recharge
                    </Link>
                    <Link
                      to="/transactions"
                      state={{ merchant_group_id: w.merchant_group_id }}
                      className="btn-secondary flex-1 text-xs"
                    >
                      History
                    </Link>
                  </div>
                </div>
              );
            })}
          </div>
        </>
      )}
    </div>
  );
}
