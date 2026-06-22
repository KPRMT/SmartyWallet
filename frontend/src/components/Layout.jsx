import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const customerLinks = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/recharge', label: 'Recharge' },
  { to: '/checkout', label: 'Checkout' },
  { to: '/transactions', label: 'History' },
];

const adminLinks = [
  { to: '/admin', label: 'Overview', end: true },
  { to: '/admin/merchant-groups', label: 'Groups' },
  { to: '/admin/stores', label: 'Stores' },
  { to: '/admin/discount-rules', label: 'Discounts' },
  { to: '/admin/wallets', label: 'Wallets' },
  { to: '/admin/adjust', label: 'Adjust' },
  { to: '/admin/transactions', label: 'Reports' },
];

function NavItem({ to, label, end }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        [
          'rounded-md px-3 py-2 text-sm font-medium transition',
          isActive ? 'bg-brand-600 text-white' : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900',
        ].join(' ')
      }
    >
      {label}
    </NavLink>
  );
}

export default function Layout() {
  const { user, isAdmin, logout } = useAuth();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate('/login', { replace: true });
  }

  return (
    <div className="flex min-h-screen flex-col">
      <header className="sticky top-0 z-40 border-b border-slate-200 bg-white/90 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
          <div className="flex items-center gap-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-brand-600 text-sm font-black text-white">
              S
            </div>
            <span className="text-lg font-bold text-slate-900">SmartyWallet</span>
          </div>

          <nav className="flex flex-1 flex-wrap items-center gap-1">
            {customerLinks.map((l) => (
              <NavItem key={l.to} {...l} />
            ))}
            {isAdmin && (
              <>
                <span className="mx-2 hidden h-5 w-px bg-slate-200 sm:block" />
                {adminLinks.map((l) => (
                  <NavItem key={l.to} {...l} />
                ))}
              </>
            )}
          </nav>

          <div className="flex items-center gap-3">
            <div className="hidden text-right sm:block">
              <p className="text-sm font-semibold leading-tight text-slate-800">{user?.full_name}</p>
              <p className="text-xs leading-tight text-slate-400">
                {user?.email} · {user?.role}
              </p>
            </div>
            <button onClick={handleLogout} className="btn-secondary">
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8">
        <Outlet />
      </main>

      <footer className="border-t border-slate-200 bg-white py-4 text-center text-xs text-slate-400">
        SmartyWallet — closed-loop prepaid wallet demo
      </footer>
    </div>
  );
}
