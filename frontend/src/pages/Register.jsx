import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Alert, Field } from '../components/ui';

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({ full_name: '', email: '', password: '' });
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const passwordError = form.password && form.password.length < 6 ? 'Minimum 6 characters' : '';

  function update(e) {
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));
  }

  async function onSubmit(e) {
    e.preventDefault();
    if (passwordError) return;
    setError('');
    setSubmitting(true);
    try {
      await register(form);
      navigate('/', { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-50 to-slate-100 px-4">
      <div className="w-full max-w-md">
        <div className="mb-6 text-center">
          <div className="mx-auto mb-3 flex h-12 w-12 items-center justify-center rounded-xl bg-brand-600 text-xl font-black text-white">
            S
          </div>
          <h1 className="text-2xl font-bold text-slate-900">Create your account</h1>
          <p className="text-sm text-slate-500">Start using SmartyWallet in seconds</p>
        </div>

        <form onSubmit={onSubmit} className="card space-y-4 p-6">
          <Alert>{error}</Alert>
          <Field label="Full name">
            <input
              className="input"
              type="text"
              name="full_name"
              value={form.full_name}
              onChange={update}
              required
              placeholder="Jane Doe"
            />
          </Field>
          <Field label="Email">
            <input
              className="input"
              type="email"
              name="email"
              value={form.email}
              onChange={update}
              required
              autoComplete="email"
              placeholder="you@example.com"
            />
          </Field>
          <Field label="Password" error={passwordError} hint="At least 6 characters">
            <input
              className={`input ${passwordError ? 'input-error' : ''}`}
              type="password"
              name="password"
              value={form.password}
              onChange={update}
              required
              autoComplete="new-password"
              placeholder="••••••••"
            />
          </Field>
          <button type="submit" className="btn-primary w-full" disabled={submitting}>
            {submitting ? 'Creating…' : 'Create account'}
          </button>
          <p className="text-center text-sm text-slate-500">
            Already have an account?{' '}
            <Link to="/login" className="font-semibold text-brand-600 hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}
