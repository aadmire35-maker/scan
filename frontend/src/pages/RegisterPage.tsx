import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { getDashboardPath } from '../components/Navbar';

export function RegisterPage() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [role, setRole] = useState<'patient' | 'doctor' | 'hospital'>('patient');
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    mobile: '',
    password: '',
    city: 'Bengaluru',
    specialization: 'Radiologist',
    qualifications: 'MBBS, MD',
    registration_number: '',
    hospital_name: '',
    facility_type: 'Hospital',
    consultation_fee: '700',
    experience_years: '5',
    whatsapp_number: '',
  });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      const user = await register({
        ...form,
        role,
        email: form.email || null,
        mobile: form.mobile || null,
        consultation_fee: Number(form.consultation_fee) || 600,
        experience_years: Number(form.experience_years) || 1,
      });
      navigate(getDashboardPath(user.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mx-auto max-w-xl px-4 py-12">
      <div className="card p-8">
        <div className="text-center">
          <h1 className="text-2xl font-extrabold text-slate-900">Create Your MediScan AI Account</h1>
          <p className="mt-1 text-sm text-slate-500">Choose your role to get started</p>
        </div>

        <div className="mt-6 grid grid-cols-3 gap-2 rounded-xl bg-slate-100 p-1">
          {(['patient', 'doctor', 'hospital'] as const).map((r) => (
            <button
              key={r}
              type="button"
              onClick={() => setRole(r)}
              className={`rounded-lg py-2 text-sm font-semibold capitalize transition ${
                role === r ? 'bg-white text-brand-700 shadow-sm' : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {r}
            </button>
          ))}
        </div>

        {error && <div className="mt-4 rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="label">{role === 'hospital' ? 'Organisation Name' : 'Full Name'}</label>
            <input required className="input" value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })} />
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Email Address</label>
              <input type="email" className="input" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <label className="label">Mobile Number</label>
              <input className="input" placeholder="9876543210" value={form.mobile} onChange={(e) => setForm({ ...form, mobile: e.target.value })} />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label className="label">Password (min 6 chars)</label>
              <input required minLength={6} type="password" className="input" value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
            </div>
            <div>
              <label className="label">City</label>
              <input className="input" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
          </div>

          {role === 'doctor' && (
            <div className="space-y-4 rounded-xl border border-tealcare-200 bg-tealcare-50/40 p-4">
              <p className="text-xs font-semibold text-tealcare-900">
                Doctor profiles are marked &ldquo;Verification Pending&rdquo; until reviewed by an administrator.
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Specialization</label>
                  <select className="input" value={form.specialization} onChange={(e) => setForm({ ...form, specialization: e.target.value })}>
                    <option>Radiologist</option>
                    <option>Pulmonologist</option>
                    <option>Orthopaedic Specialist</option>
                    <option>Neurologist</option>
                    <option>Neurosurgeon</option>
                    <option>Cardiologist</option>
                    <option>General Physician</option>
                  </select>
                </div>
                <div>
                  <label className="label">Qualifications</label>
                  <input className="input" value={form.qualifications} onChange={(e) => setForm({ ...form, qualifications: e.target.value })} />
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label className="label">Hospital / Clinic Name</label>
                  <input className="input" value={form.hospital_name} onChange={(e) => setForm({ ...form, hospital_name: e.target.value })} />
                </div>
                <div>
                  <label className="label">Medical Council Reg. No.</label>
                  <input className="input" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} />
                </div>
              </div>
              <div className="grid gap-4 sm:grid-cols-3">
                <div>
                  <label className="label">Fee (INR)</label>
                  <input type="number" className="input" value={form.consultation_fee} onChange={(e) => setForm({ ...form, consultation_fee: e.target.value })} />
                </div>
                <div>
                  <label className="label">Experience (Yrs)</label>
                  <input type="number" className="input" value={form.experience_years} onChange={(e) => setForm({ ...form, experience_years: e.target.value })} />
                </div>
                <div>
                  <label className="label">WhatsApp No.</label>
                  <input className="input" value={form.whatsapp_number} onChange={(e) => setForm({ ...form, whatsapp_number: e.target.value })} />
                </div>
              </div>
            </div>
          )}

          {role === 'hospital' && (
            <div className="grid gap-4 rounded-xl border border-brand-200 bg-brand-50/40 p-4 sm:grid-cols-2">
              <div>
                <label className="label">Facility Type</label>
                <select className="input" value={form.facility_type} onChange={(e) => setForm({ ...form, facility_type: e.target.value })}>
                  <option>Hospital</option>
                  <option>Diagnostic Centre</option>
                </select>
              </div>
              <div>
                <label className="label">Registration Number</label>
                <input className="input" value={form.registration_number} onChange={(e) => setForm({ ...form, registration_number: e.target.value })} />
              </div>
            </div>
          )}

          <button type="submit" disabled={loading} className="btn-primary w-full">
            <UserPlus className="h-4 w-4" /> {loading ? 'Creating Account...' : `Register as ${role}`}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-600">
          Already registered?{' '}
          <Link to="/login" className="font-semibold text-brand-600 hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </div>
  );
}
