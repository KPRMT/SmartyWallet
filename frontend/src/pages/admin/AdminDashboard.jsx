import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AdminApi } from '../../api/client';
import { PageHeader, Alert } from '../../components/ui';

const cards = [
  { to: '/admin/merchant-groups', title: 'Merchant Groups', desc: 'Create and view merchant groups.' },
  { to: '/admin/stores', title: 'Stores', desc: 'Manage stores within each group.' },
  { to: '/admin/discount-rules', title: 'Discount Rules', desc: 'Recharge bonus & spend discount rules.' },
  { to: '/admin/wallets', title: 'Wallets', desc: 'Search wallets by group or user.' },
  { to: '/admin/adjust', title: 'Wallet Adjust', desc: 'Credit or debit a wallet with a reason.' },
  { to: '/admin/transactions', title: 'Transaction Reports', desc: 'Filter transactions across the system.' },
];

export default function AdminDashboard() {
  const [groups, setGroups] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    (async () => {
      try {
        setGroups(await AdminApi.listGroups());
      } catch (err) {
        setError(err.message);
      }
    })();
  }, []);

  return (
    <div>
      <PageHeader
        title="Admin overview"
        subtitle={groups ? `${groups.length} merchant group(s) configured` : 'Manage the SmartyWallet platform'}
      />
      <Alert>{error}</Alert>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {cards.map((c) => (
          <Link key={c.to} to={c.to} className="card p-5 transition hover:border-brand-400 hover:shadow-md">
            <h3 className="text-base font-semibold text-slate-900">{c.title}</h3>
            <p className="mt-1 text-sm text-slate-500">{c.desc}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
