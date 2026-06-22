import { Routes, Route, Navigate } from 'react-router-dom';
import Layout from './components/Layout';
import { ProtectedRoute, AdminRoute } from './components/routes';

import Login from './pages/Login';
import Register from './pages/Register';
import Dashboard from './pages/Dashboard';
import Recharge from './pages/Recharge';
import Checkout from './pages/Checkout';
import Transactions from './pages/Transactions';

import AdminDashboard from './pages/admin/AdminDashboard';
import AdminGroups from './pages/admin/AdminGroups';
import AdminStores from './pages/admin/AdminStores';
import AdminDiscountRules from './pages/admin/AdminDiscountRules';
import AdminWallets from './pages/admin/AdminWallets';
import AdminAdjust from './pages/admin/AdminAdjust';
import AdminTransactions from './pages/admin/AdminTransactions';

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<Dashboard />} />
        <Route path="/recharge" element={<Recharge />} />
        <Route path="/checkout" element={<Checkout />} />
        <Route path="/transactions" element={<Transactions />} />

        <Route
          path="/admin"
          element={
            <AdminRoute>
              <AdminDashboard />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/merchant-groups"
          element={
            <AdminRoute>
              <AdminGroups />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/stores"
          element={
            <AdminRoute>
              <AdminStores />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/discount-rules"
          element={
            <AdminRoute>
              <AdminDiscountRules />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/wallets"
          element={
            <AdminRoute>
              <AdminWallets />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/adjust"
          element={
            <AdminRoute>
              <AdminAdjust />
            </AdminRoute>
          }
        />
        <Route
          path="/admin/transactions"
          element={
            <AdminRoute>
              <AdminTransactions />
            </AdminRoute>
          }
        />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
