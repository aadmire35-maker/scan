import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, Lock, LogIn } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getDashboardPath } from '../components/Navbar';

const DEMO_ACCOUNTS = [
  { label: 'Patient', email: 'patient@mediscan.demo', pass: 'Patient@123', badge: 'bg-brand-50 text-brand-700 border-brand-200' },
  { label: 'Doctor (Verified)', email: 'dr.meera@mediscan.demo', pass: 'Doctor@123', badge: 'bg-tealcare-50 text-tealcare-800 border-tealcare-200' },
  { label: 'Hospital', email: 'hospital@apollo-demo.mediscan.demo', pass: 'Hospital@123', badge: 'bg-indigo-50 text-indigo-800 border-indigo-200' },
  { label: 'Admin', email: 'admin@mediscan.demo', pass: 'Admin@123', badge: 'bg-slate-100 text-slate-800 border-slate-300' },
];

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [identifier, setIdentifier] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user = await login(identifier, password);
      navigate(getDashboardPath(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto flex min-h-[75vh] max-w-md flex-col justify-center px-4 py-12">
      <div className="card p-8">
        <div className="mb-6 text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-brand-600 to-tealcare-600 text-white shadow-sm">
            <Activity className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-2xl font-extrabold text-slate-900">Sign in to MediScan AI</h1>
          <p className="mt-1 text-sm text-slate-500">Use your email address or mobile number</p>
        </div>

        {error && <div className="mb-4 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="label">Email or Mobile Number</label>
            <input
              required
              className="input"
              placeholder="patient@mediscan.demo or 9876543210"
              value={identifier}
              onChange={(e) => setIdentifier(e.target.value)}
            />
          </div>
          <div>
            <label className="label">Password</label>
            <input
              required
              type="password"
              className="input"
              placeholder="Enter password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
            />
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full">
            <LogIn className="h-4 w-4" /> {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <div className="mt-6 border-t border-slate-100 pt-5">
          <div className="mb-2.5 flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-slate-500">
            <Lock className="h-3.5 w-3.5" /> Synthetic Demo Accounts (Click to Autofill)
          </div>
          <div className="grid grid-cols-2 gap-2">
            {DEMO_ACCOUNTS.map((acc) => (
              <button
                key={acc.label}
                type="button"
                onClick={() => {
                  setIdentifier(acc.email);
                  setPassword(acc.pass);
                }}
                className={`rounded-xl border px-2.5 py-2 text-left text-xs font-semibold transition hover:opacity-80 ${acc.badge}`}
              >
                {acc.label}
              </button>
            ))}
          </div>
        </div>

        <p className="mt-6 text-center text-sm text-slate-600">
          Don&apos;t have an account?{' '}
          <Link to="/register" className="font-semibold text-brand-600 hover:underline">
            Register here
          </Link>
        </p>
      </div>
    </div>
  );
}
