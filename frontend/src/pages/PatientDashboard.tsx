import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Bell, CalendarCheck, Download, Eye, Shield, Trash2, UploadCloud } from 'lucide-react';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from 'chart.js';
import { Bar } from 'react-chartjs-2';
import { useAuth } from '../context/AuthContext';
import { apiFetch, apiUrl, withTokenQuery } from '../lib/api';
import type { AppointmentItem, NotificationItem, ScanItem } from '../types';
import { AppointmentStatusBadge, ModelStatusBadge } from '../components/StatusBadge';

ChartJS.register(ArcElement, BarElement, CategoryScale, LinearScale, Tooltip, Legend);

export function PatientDashboard() {
  const { user, refreshUser } = useAuth();
  const [scans, setScans] = useState<ScanItem[]>([]);
  const [appointments, setAppointments] = useState<AppointmentItem[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [tab, setTab] = useState<'overview' | 'scans' | 'appointments' | 'privacy'>('overview');
  const [allowTraining, setAllowTraining] = useState(Boolean(user?.patient_profile?.privacy_allow_ai_training));
  const [deidentify, setDeidentify] = useState(user?.patient_profile?.privacy_default_deidentify ?? true);
  const [savedMsg, setSavedMsg] = useState<string | null>(null);

  const loadAll = () => {
    apiFetch<ScanItem[]>('/api/scans').then(setScans).catch(() => {});
    apiFetch<AppointmentItem[]>('/api/appointments').then(setAppointments).catch(() => {});
    apiFetch<NotificationItem[]>('/api/notifications').then(setNotifications).catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleDeleteScan = async (id: string) => {
    if (!confirm('Permanently delete this encrypted scan and its report?')) return;
    await apiFetch(`/api/scans/${id}`, { method: 'DELETE' });
    setScans((prev) => prev.filter((s) => s.id !== id));
  };

  const handleCancelAppointment = async (id: string) => {
    await apiFetch(`/api/appointments/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status: 'Cancelled' }),
    });
    loadAll();
  };

  const handleSavePrivacy = async () => {
    await apiFetch('/api/auth/patient-profile', {
      method: 'PUT',
      body: JSON.stringify({
        privacy_allow_ai_training: allowTraining,
        privacy_default_deidentify: deidentify,
      }),
    });
    await refreshUser();
    setSavedMsg('Privacy preferences saved and logged in your consent history.');
    setTimeout(() => setSavedMsg(null), 3500);
  };

  const modalityMap: Record<string, number> = {};
  scans.forEach((s) => {
    modalityMap[s.detected_modality] = (modalityMap[s.detected_modality] || 0) + 1;
  });

  const chartData = {
    labels: Object.keys(modalityMap).length ? Object.keys(modalityMap) : ['No Scans Yet'],
    datasets: [
      {
        label: 'Uploaded Scans',
        data: Object.keys(modalityMap).length ? Object.values(modalityMap) : [0],
        backgroundColor: ['#0b6fd3', '#0d9488', '#6366f1', '#f59e0b'],
        borderRadius: 8,
      },
    ],
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Patient Portal</span>
          <h1 className="mt-1 text-3xl font-extrabold text-slate-900">Welcome, {user?.full_name}</h1>
        </div>
        <div className="flex gap-2.5">
          <Link to="/doctors" className="btn-secondary">Find Doctors</Link>
          <Link to="/upload" className="btn-primary">
            <UploadCloud className="h-4 w-4" /> Upload New Scan
          </Link>
        </div>
      </div>

      {/* Tabs */}
      <div className="mt-6 flex flex-wrap gap-2 border-b border-slate-200 pb-2">
        {(['overview', 'scans', 'appointments', 'privacy'] as const).map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`rounded-xl px-4 py-2 text-sm font-semibold capitalize transition ${
              tab === t ? 'bg-brand-600 text-white' : 'text-slate-600 hover:bg-slate-100'
            }`}
          >
            {t}
          </button>
        ))}
      </div>

      {tab === 'overview' && (
        <div className="mt-6 space-y-6">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {[
              { label: 'Uploaded Scans', val: scans.length, color: 'text-brand-700' },
              { label: 'Upcoming / Active Appts', val: appointments.filter((a) => ['Pending', 'Confirmed', 'Rescheduled'].includes(a.status)).length, color: 'text-tealcare-700' },
              { label: 'Doctor Reviewed', val: scans.filter((s) => s.report?.doctor_review_status === 'reviewed').length, color: 'text-emerald-700' },
              { label: 'Unread Notifications', val: notifications.filter((n) => !n.is_read).length, color: 'text-amber-700' },
            ].map((stat) => (
              <div key={stat.label} className="card p-5">
                <div className="text-xs font-semibold uppercase tracking-wide text-slate-500">{stat.label}</div>
                <div className={`mt-2 text-3xl font-extrabold ${stat.color}`}>{stat.val}</div>
              </div>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="card p-6">
              <h3 className="text-base font-bold text-slate-900">Your Scan History by Modality</h3>
              <p className="text-xs text-slate-500">Counts only — does not imply any medical conclusion.</p>
              <div className="mt-4 h-56">
                <Bar data={chartData} options={{ responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } }} />
              </div>
            </div>

            <div className="card p-6">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-base font-bold text-slate-900">
                  <Bell className="h-4 w-4 text-brand-600" /> Recent Notifications
                </h3>
                <button
                  onClick={async () => {
                    await apiFetch('/api/notifications/read-all', { method: 'POST' });
                    loadAll();
                  }}
                  className="text-xs font-semibold text-brand-600 hover:underline"
                >
                  Mark all read
                </button>
              </div>
              <div className="mt-3 space-y-2.5 max-h-56 overflow-y-auto">
                {notifications.length === 0 ? (
                  <p className="text-sm text-slate-500">No notifications yet.</p>
                ) : (
                  notifications.slice(0, 6).map((n) => (
                    <div key={n.id} className={`rounded-xl border p-3 text-xs ${n.is_read ? 'border-slate-100 bg-white' : 'border-brand-200 bg-brand-50/50'}`}>
                      <div className="font-bold text-slate-900">{n.title}</div>
                      <p className="mt-0.5 text-slate-600">{n.message}</p>
                    </div>
                  ))
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {tab === 'scans' && (
        <div className="mt-6 space-y-3">
          {scans.length === 0 ? (
            <div className="card p-10 text-center">
              <p className="text-slate-600">You haven&apos;t uploaded any scans yet.</p>
              <Link to="/upload" className="btn-primary mt-4">Upload Your First Scan</Link>
            </div>
          ) : (
            scans.map((s) => (
              <div key={s.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-base font-bold text-slate-900">{s.detected_modality} — {s.anatomical_region}</span>
                    {s.report && <ModelStatusBadge status={s.report.model_status} />}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {s.original_filename} • {s.slice_count} file(s) • Uploaded {new Date(s.created_at).toLocaleDateString()}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Link to={`/results/${s.id}`} className="btn-secondary px-3 py-1.5 text-xs">
                    <Eye className="h-3.5 w-3.5" /> View
                  </Link>
                  <a href={s.is_synthetic_example ? apiUrl(s.pdf_report_url) : withTokenQuery(s.pdf_report_url)} target="_blank" rel="noreferrer" className="btn-secondary px-3 py-1.5 text-xs">
                    <Download className="h-3.5 w-3.5" /> PDF
                  </a>
                  {!s.is_synthetic_example && (
                    <button onClick={() => handleDeleteScan(s.id)} className="btn-secondary border-rose-200 px-3 py-1.5 text-xs text-rose-600 hover:bg-rose-50">
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'appointments' && (
        <div className="mt-6 space-y-3">
          {appointments.length === 0 ? (
            <div className="card p-10 text-center">
              <p className="text-slate-600">No appointments booked yet.</p>
              <Link to="/book" className="btn-primary mt-4"><CalendarCheck className="h-4 w-4" /> Book Consultation</Link>
            </div>
          ) : (
            appointments.map((a) => (
              <div key={a.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-brand-700">{a.appointment_code}</span>
                    <AppointmentStatusBadge status={a.status} />
                  </div>
                  <div className="mt-1 text-base font-bold text-slate-900">{a.doctor_name} ({a.doctor_specialization})</div>
                  <p className="text-xs text-slate-500">
                    {a.appointment_date} at {a.appointment_time} • <span className="capitalize">{a.consultation_type}</span> • {a.hospital_name}
                  </p>
                </div>
                {['Pending', 'Confirmed'].includes(a.status) && (
                  <button onClick={() => handleCancelAppointment(a.id)} className="btn-secondary border-rose-200 px-3 py-1.5 text-xs text-rose-600 hover:bg-rose-50">
                    Cancel
                  </button>
                )}
              </div>
            ))
          )}
        </div>
      )}

      {tab === 'privacy' && (
        <div className="card mt-6 max-w-2xl p-6">
          <div className="flex items-center gap-2">
            <Shield className="h-5 w-5 text-tealcare-600" />
            <h3 className="text-lg font-bold text-slate-900">Privacy & Consent Controls</h3>
          </div>
          <p className="mt-1 text-xs text-slate-500">Aligned with India&apos;s DPDP privacy principles. Changes are recorded in your consent log.</p>
          {savedMsg && <div className="mt-3 rounded-xl bg-tealcare-50 px-3 py-2 text-xs font-semibold text-tealcare-800">{savedMsg}</div>}
          <div className="mt-5 space-y-4 text-sm">
            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-4">
              <input type="checkbox" checked={deidentify} onChange={(e) => setDeidentify(e.target.checked)} className="mt-1 h-4 w-4 rounded" />
              <div>
                <div className="font-semibold text-slate-900">De-identify shared metadata by default</div>
                <div className="text-xs text-slate-500">Strip patient-identifying DICOM tags from previews and share links.</div>
              </div>
            </label>
            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-slate-200 p-4">
              <input type="checkbox" checked={allowTraining} onChange={(e) => setAllowTraining(e.target.checked)} className="mt-1 h-4 w-4 rounded" />
              <div>
                <div className="font-semibold text-slate-900">Opt-in: Allow anonymized research / AI evaluation</div>
                <div className="text-xs text-slate-500">OFF by default. MediScan AI never uses your medical images for AI training without explicit consent.</div>
              </div>
            </label>
            <button onClick={handleSavePrivacy} className="btn-teal">Save Preferences</button>
          </div>
        </div>
      )}
    </div>
  );
}
