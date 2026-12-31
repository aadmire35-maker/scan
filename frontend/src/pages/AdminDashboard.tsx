import { useEffect, useState } from 'react';
import { Bar, Doughnut } from 'react-chartjs-2';
import { ShieldCheck, Check, X, Server, Activity } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { VerifiedDoctorBadge } from '../components/StatusBadge';

interface AdminOverview {
  metrics: Record<string, number>;
  charts: {
    modality_breakdown: Record<string, number>;
    model_status_breakdown: Record<string, number>;
    appointment_status_breakdown: Record<string, number>;
  };
  ai_system_status: Record<string, string | boolean>;
}

interface AdminDoctor {
  id: string;
  full_name: string;
  email: string;
  specialization: string;
  qualifications: string;
  registration_number: string;
  hospital_name: string;
  city: string;
  verification_status: string;
}

interface AdminUser {
  id: string;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

interface AuditEntry {
  id: string;
  actor_role: string;
  action: string;
  resource_type: string;
  ip_address: string;
  created_at: string;
}

export function AdminDashboard() {
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [doctors, setDoctors] = useState<AdminDoctor[]>([]);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [logs, setLogs] = useState<AuditEntry[]>([]);
  const [tab, setTab] = useState<'analytics' | 'verification' | 'users' | 'security'>('analytics');

  const loadAll = () => {
    apiFetch<AdminOverview>('/api/admin/overview').then(setOverview).catch(() => {});
    apiFetch<AdminDoctor[]>('/api/admin/doctors').then(setDoctors).catch(() => {});
    apiFetch<AdminUser[]>('/api/admin/users').then(setUsers).catch(() => {});
    apiFetch<AuditEntry[]>('/api/admin/audit-logs').then(setLogs).catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const verifyDoctor = async (id: string, status: 'verified' | 'rejected') => {
    await apiFetch(`/api/admin/doctors/${id}/verify`, {
      method: 'PATCH',
      body: JSON.stringify({ status, notes: `Marked ${status} by administrator.` }),
    });
    loadAll();
  };

  const toggleUser = async (id: string) => {
    await apiFetch(`/api/admin/users/${id}/toggle-active`, { method: 'PATCH' });
    loadAll();
  };

  if (!overview) return <div className="py-16 text-center text-slate-500">Loading administrator console...</div>;

  const modLabels = Object.keys(overview.charts.modality_breakdown);
  const apptLabels = Object.keys(overview.charts.appointment_status_breakdown);

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-slate-500">Administration & Governance</span>
          <h1 className="mt-1 flex items-center gap-2 text-3xl font-extrabold text-slate-900">
            <ShieldCheck className="h-7 w-7 text-brand-600" /> Admin Control Center
          </h1>
        </div>
      </div>

      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(['analytics', 'verification', 'users', 'security'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-xl px-4 py-2 text-sm font-semibold capitalize transition ${
              tab === t ? 'bg-slate-900 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'analytics' && (
        <div className="mt-6 space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Total Users', val: overview.metrics.total_users },
              { label: 'Verified Doctors', val: `${overview.metrics.verified_doctors} / ${overview.metrics.doctors}` },
              { label: 'Pending Verification', val: overview.metrics.pending_doctors },
              { label: 'Scans Uploaded', val: overview.metrics.scans_uploaded },
            ].map((k) => (
              <div key={k.label} className="card p-5">
                <div className="text-xs font-semibold uppercase text-slate-500">{k.label}</div>
                <div className="mt-2 text-3xl font-extrabold text-slate-900">{k.val}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card p-6">
              <h3 className="text-sm font-bold text-slate-900">Scans by Modality</h3>
              <div className="mt-4 h-52">
                <Doughnut
                  data={{
                    labels: modLabels.length ? modLabels : ['None'],
                    datasets: [{ data: modLabels.length ? Object.values(overview.charts.modality_breakdown) : [1], backgroundColor: ['#0b6fd3', '#0d9488', '#f59e0b', '#e11d48'] }],
                  }}
                  options={{ responsive: true, maintainAspectRatio: false }}
                />
              </div>
            </div>

            <div className="card p-6">
              <h3 className="text-sm font-bold text-slate-900">Appointment Statuses</h3>
              <div className="mt-4 h-52">
                <Bar
                  data={{
                    labels: apptLabels.length ? apptLabels : ['None'],
                    datasets: [{ label: 'Count', data: apptLabels.length ? Object.values(overview.charts.appointment_status_breakdown) : [0], backgroundColor: '#0d9488', borderRadius: 6 }],
                  }}
                  options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }}
                />
              </div>
            </div>

            <div className="card p-6">
              <h3 className="flex items-center gap-1.5 text-sm font-bold text-slate-900">
                <Server className="h-4 w-4 text-brand-600" /> AI & Integration Monitor
              </h3>
              <div className="mt-4 space-y-2.5 text-xs">
                {Object.entries(overview.ai_system_status).map(([k, v]) => (
                  <div key={k} className="flex justify-between rounded-lg bg-slate-50 px-3 py-2">
                    <span className="capitalize text-slate-600">{k.replace(/_/g, ' ')}</span>
                    <strong className="text-slate-900">{String(v)}</strong>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'verification' && (
        <div className="mt-6 space-y-3">
          {doctors.map((d) => (
            <div key={d.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-bold text-slate-900">{d.full_name}</span>
                  <VerifiedDoctorBadge status={d.verification_status} />
                </div>
                <p className="mt-1 text-xs text-slate-600">
                  {d.specialization} • {d.qualifications} • Reg: {d.registration_number || 'N/A'} • {d.hospital_name} ({d.city})
                </p>
              </div>
              <div className="flex gap-2">
                {d.verification_status !== 'verified' && (
                  <button onClick={() => verifyDoctor(d.id, 'verified')} className="btn-teal px-3 py-1.5 text-xs">
                    <Check className="h-3.5 w-3.5" /> Verify
                  </button>
                )}
                {d.verification_status !== 'rejected' && (
                  <button onClick={() => verifyDoctor(d.id, 'rejected')} className="btn-secondary border-rose-200 px-3 py-1.5 text-xs text-rose-600">
                    <X className="h-3.5 w-3.5" /> Reject
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === 'users' && (
        <div className="card mt-6 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-slate-200 bg-slate-50 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Name</th>
                <th className="px-4 py-3">Email</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="px-4 py-3 font-semibold text-slate-900">{u.full_name}</td>
                  <td className="px-4 py-3 text-xs text-slate-600">{u.email || '—'}</td>
                  <td className="px-4 py-3 capitalize text-xs">{u.role}</td>
                  <td className="px-4 py-3">
                    <span className={`badge ${u.is_active ? 'bg-tealcare-50 text-tealcare-800' : 'bg-rose-50 text-rose-700'}`}>
                      {u.is_active ? 'Active' : 'Suspended'}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    {u.role !== 'admin' && (
                      <button onClick={() => toggleUser(u.id)} className="text-xs font-semibold text-brand-600 hover:underline">
                        {u.is_active ? 'Suspend' : 'Activate'}
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'security' && (
        <div className="card mt-6 overflow-x-auto">
          <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3.5 text-sm font-bold text-slate-900">
            <Activity className="h-4 w-4 text-brand-600" /> Recent Security Audit Logs
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Timestamp</th>
                <th className="px-4 py-2.5">Action</th>
                <th className="px-4 py-2.5">Role</th>
                <th className="px-4 py-2.5">Resource</th>
                <th className="px-4 py-2.5">IP</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="px-4 py-2 text-slate-500">{new Date(l.created_at).toLocaleString()}</td>
                  <td className="px-4 py-2 font-mono font-semibold text-slate-800">{l.action}</td>
                  <td className="px-4 py-2 capitalize">{l.actor_role || 'anon'}</td>
                  <td className="px-4 py-2">{l.resource_type || '—'}</td>
                  <td className="px-4 py-2 text-slate-500">{l.ip_address || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
