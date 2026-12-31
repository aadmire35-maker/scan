import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Check, Eye, FileCheck, MessageCircle, X } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { AppointmentItem, ScanItem } from '../types';
import { AppointmentStatusBadge, ModelStatusBadge, VerifiedDoctorBadge } from '../components/StatusBadge';

export function DoctorDashboard() {
  const { user } = useAuth();
  const [appointments, setAppointments] = useState<AppointmentItem[]>([]);
  const [sharedScans, setSharedScans] = useState<ScanItem[]>([]);
  const [reviewing, setReviewing] = useState<ScanItem | null>(null);
  const [observations, setObservations] = useState('');
  const [finalAssessment, setFinalAssessment] = useState('');
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadData = () => {
    apiFetch<AppointmentItem[]>('/api/appointments').then(setAppointments).catch(() => {});
    apiFetch<ScanItem[]>('/api/scans').then(setSharedScans).catch(() => {});
  };

  useEffect(() => {
    loadData();
  }, []);

  const updateApptStatus = async (id: string, status: string) => {
    await apiFetch(`/api/appointments/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    });
    loadData();
  };

  const submitReview = async () => {
    if (!reviewing) return;
    await apiFetch(`/api/doctors/reports/${reviewing.id}/review`, {
      method: 'POST',
      body: JSON.stringify({ observations, final_assessment: finalAssessment }),
    });
    setFeedback(`Clinical assessment saved for ${reviewing.original_filename}.`);
    setReviewing(null);
    setObservations('');
    setFinalAssessment('');
    loadData();
    setTimeout(() => setFeedback(null), 4000);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2.5">
            <span className="text-xs font-bold uppercase tracking-widest text-tealcare-600">Doctor Portal</span>
            {user?.doctor_profile && <VerifiedDoctorBadge status={user.doctor_profile.verification_status} />}
          </div>
          <h1 className="mt-1 text-3xl font-extrabold text-slate-900">{user?.full_name}</h1>
          <p className="text-sm text-slate-500">
            {user?.doctor_profile?.specialization} • {user?.doctor_profile?.hospital_name}
          </p>
        </div>
      </div>

      {feedback && (
        <div className="mt-4 rounded-xl border border-tealcare-200 bg-tealcare-50 px-4 py-3 text-sm font-medium text-tealcare-900">
          {feedback}
        </div>
      )}

      {/* KPIs */}
      <div className="mt-6 grid gap-4 sm:grid-cols-4">
        {[
          { label: 'Total Appointments', val: appointments.length, c: 'text-brand-700' },
          { label: 'Pending Requests', val: appointments.filter((a) => a.status === 'Pending').length, c: 'text-amber-600' },
          { label: 'Shared Patient Scans', val: sharedScans.length, c: 'text-tealcare-700' },
          { label: 'Completed Reviews', val: sharedScans.filter((s) => s.report?.doctor_review_status === 'reviewed').length, c: 'text-emerald-700' },
        ].map((k) => (
          <div key={k.label} className="card p-5">
            <div className="text-xs font-semibold uppercase text-slate-500">{k.label}</div>
            <div className={`mt-2 text-3xl font-extrabold ${k.c}`}>{k.val}</div>
          </div>
        ))}
      </div>

      {/* Appointments */}
      <div className="mt-8">
        <h2 className="text-xl font-bold text-slate-900">Incoming Appointment Requests</h2>
        <div className="mt-3 space-y-3">
          {appointments.length === 0 ? (
            <div className="card p-8 text-center text-sm text-slate-500">No appointment requests yet.</div>
          ) : (
            appointments.map((a) => (
              <div key={a.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-brand-700">{a.appointment_code}</span>
                    <AppointmentStatusBadge status={a.status} />
                    {a.consent_share_report && a.scan_id && (
                      <span className="badge bg-tealcare-50 text-tealcare-800 border border-tealcare-200">Report Shared</span>
                    )}
                  </div>
                  <div className="mt-1 text-base font-bold text-slate-900">{a.patient_name}</div>
                  <p className="text-xs text-slate-500">
                    {a.appointment_date} at {a.appointment_time} • <span className="capitalize">{a.consultation_type}</span>
                    {a.patient_notes ? ` • Note: ${a.patient_notes}` : ''}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  {a.patient_mobile && (
                    <a
                      href={`https://wa.me/${a.patient_mobile.replace(/\D/g, '')}`}
                      target="_blank"
                      rel="noreferrer"
                      className="btn-secondary border-emerald-200 px-3 py-1.5 text-xs text-emerald-700"
                    >
                      <MessageCircle className="h-3.5 w-3.5" /> WhatsApp
                    </a>
                  )}
                  {a.status === 'Pending' && (
                    <>
                      <button onClick={() => updateApptStatus(a.id, 'Confirmed')} className="btn-teal px-3 py-1.5 text-xs">
                        <Check className="h-3.5 w-3.5" /> Accept
                      </button>
                      <button onClick={() => updateApptStatus(a.id, 'Cancelled')} className="btn-secondary border-rose-200 px-3 py-1.5 text-xs text-rose-600">
                        <X className="h-3.5 w-3.5" /> Decline
                      </button>
                    </>
                  )}
                  {a.status === 'Confirmed' && (
                    <button onClick={() => updateApptStatus(a.id, 'Completed')} className="btn-primary px-3 py-1.5 text-xs">
                      Mark Completed
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Shared Scans for Clinical Review */}
      <div className="mt-8">
        <h2 className="text-xl font-bold text-slate-900">Patient Scans Shared With Permission</h2>
        <div className="mt-3 space-y-3">
          {sharedScans.length === 0 ? (
            <div className="card p-8 text-center text-sm text-slate-500">
              No patient scans have been shared with your profile yet.
            </div>
          ) : (
            sharedScans.map((s) => (
              <div key={s.id} className="card flex flex-wrap items-center justify-between gap-4 p-5">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-slate-900">{s.patient_name}</span>
                    <span className="badge bg-brand-50 text-brand-700">{s.detected_modality}</span>
                    {s.report && <ModelStatusBadge status={s.report.model_status} />}
                  </div>
                  <p className="mt-1 text-xs text-slate-500">
                    {s.anatomical_region} • {s.original_filename} • Review:{' '}
                    <strong className={s.report?.doctor_review_status === 'reviewed' ? 'text-tealcare-700' : 'text-amber-600'}>
                      {s.report?.doctor_review_status === 'reviewed' ? 'Reviewed' : 'Pending Review'}
                    </strong>
                  </p>
                </div>
                <div className="flex gap-2">
                  <Link to={`/results/${s.id}`} className="btn-secondary px-3 py-1.5 text-xs">
                    <Eye className="h-3.5 w-3.5" /> Inspect Scan
                  </Link>
                  <button
                    onClick={() => {
                      setReviewing(s);
                      setObservations(s.report?.doctor_observations || '');
                      setFinalAssessment(s.report?.doctor_final_assessment || '');
                    }}
                    className="btn-teal px-3 py-1.5 text-xs"
                  >
                    <FileCheck className="h-3.5 w-3.5" /> Add Clinical Review
                  </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Review Modal */}
      {reviewing && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-sm">
          <div className="w-full max-w-lg rounded-2xl bg-white p-6 shadow-2xl">
            <h3 className="text-lg font-bold text-slate-900">Independent Clinical Assessment</h3>
            <p className="text-xs text-slate-500">
              {reviewing.detected_modality} • {reviewing.patient_name} (stored separately from preliminary AI output)
            </p>
            <div className="mt-4 space-y-4">
              <div>
                <label className="label">Professional Observations</label>
                <textarea rows={3} className="input" value={observations} onChange={(e) => setObservations(e.target.value)} />
              </div>
              <div>
                <label className="label">Final Clinical Assessment & Plan</label>
                <textarea rows={3} className="input" value={finalAssessment} onChange={(e) => setFinalAssessment(e.target.value)} />
              </div>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button onClick={() => setReviewing(null)} className="btn-secondary">Cancel</button>
              <button onClick={submitReview} disabled={!observations.trim() || !finalAssessment.trim()} className="btn-teal">
                Save Assessment
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
