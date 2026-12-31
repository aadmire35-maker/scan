import React, { useEffect, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { CalendarCheck, CheckCircle2, MessageCircle } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { apiFetch } from '../lib/api';
import type { AppointmentItem, Doctor, ScanItem } from '../types';
import { WhatsAppModal } from '../components/WhatsAppModal';

export function BookAppointmentPage() {
  const { doctorId } = useParams();
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const { user } = useAuth();

  const [doctors, setDoctors] = useState<Doctor[]>([]);
  const [scans, setScans] = useState<ScanItem[]>([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState(doctorId || '');
  const [selectedScanId, setSelectedScanId] = useState(params.get('scan') || '');
  const [consultationType, setConsultationType] = useState<'online' | 'offline'>('online');
  const [date, setDate] = useState(new Date(Date.now() + 86400000).toISOString().slice(0, 10));
  const [time, setTime] = useState('11:00');
  const [notes, setNotes] = useState('');
  const [consentShare, setConsentShare] = useState(true);
  const [booked, setBooked] = useState<AppointmentItem | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [showWa, setShowWa] = useState(false);

  useEffect(() => {
    apiFetch<Doctor[]>('/api/doctors?verified_only=true').then((docs) => {
      setDoctors(docs);
      if (!selectedDoctorId && docs.length > 0) setSelectedDoctorId(docs[0].id);
    });
    if (user) {
      apiFetch<ScanItem[]>('/api/scans').then(setScans).catch(() => {});
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [user]);

  const selectedDoctor = doctors.find((d) => d.id === selectedDoctorId) || null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) {
      navigate('/login');
      return;
    }
    setError(null);
    setLoading(true);
    try {
      const appt = await apiFetch<AppointmentItem>('/api/appointments', {
        method: 'POST',
        body: JSON.stringify({
          doctor_id: selectedDoctorId,
          scan_id: selectedScanId || null,
          consultation_type: consultationType,
          appointment_date: date,
          appointment_time: time,
          patient_notes: notes,
          consent_share_report: Boolean(selectedScanId && consentShare),
        }),
      });
      setBooked(appt);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to book appointment.');
    } finally {
      setLoading(false);
    }
  };

  if (booked) {
    return (
      <div className="mx-auto max-w-xl px-4 py-12">
        <div className="card p-8 text-center">
          <CheckCircle2 className="mx-auto h-14 w-14 text-tealcare-600" />
          <h1 className="mt-4 text-2xl font-extrabold text-slate-900">Appointment Requested</h1>
          <p className="mt-1 text-sm text-slate-600">
            Appointment ID: <span className="font-mono font-bold text-brand-700">{booked.appointment_code}</span>
          </p>
          <div className="mt-5 rounded-xl bg-slate-50 p-4 text-left text-sm text-slate-700">
            <p><strong>Doctor:</strong> {booked.doctor_name} ({booked.doctor_specialization})</p>
            <p><strong>Date & Time:</strong> {booked.appointment_date} at {booked.appointment_time}</p>
            <p><strong>Mode:</strong> <span className="capitalize">{booked.consultation_type}</span></p>
            <p><strong>Status:</strong> {booked.status}</p>
          </div>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/dashboard/patient" className="btn-primary">Go to Dashboard</Link>
            {selectedDoctor && (
              <button onClick={() => setShowWa(true)} className="btn-teal bg-emerald-600 hover:bg-emerald-700">
                <MessageCircle className="h-4 w-4" /> Send WhatsApp Request
              </button>
            )}
          </div>
        </div>
        {showWa && selectedDoctor && (
          <WhatsAppModal doctor={selectedDoctor} scanId={booked.scan_id || undefined} onClose={() => setShowWa(false)} />
        )}
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 sm:px-6">
      <h1 className="text-3xl font-extrabold text-slate-900">Book a Doctor Consultation</h1>
      <p className="mt-1 text-sm text-slate-600">Select a verified doctor, slot, consultation type, and optionally attach your medical scan.</p>

      {!user && (
        <div className="mt-4 flex items-center justify-between rounded-xl border border-brand-200 bg-brand-50 px-4 py-3 text-sm text-brand-900">
          <span>Please log in to confirm your appointment booking.</span>
          <Link to="/login" className="btn-primary py-1.5 text-xs">Log In</Link>
        </div>
      )}

      <form onSubmit={handleSubmit} className="card mt-6 space-y-5 p-6 sm:p-8">
        {error && <div className="rounded-xl bg-rose-50 px-3.5 py-2.5 text-sm text-rose-700">{error}</div>}

        <div>
          <label className="label">Select Verified Doctor</label>
          <select required className="input" value={selectedDoctorId} onChange={(e) => setSelectedDoctorId(e.target.value)}>
            {doctors.map((d) => (
              <option key={d.id} value={d.id}>
                {d.full_name} — {d.specialization} ({d.city}) • ₹{d.consultation_fee}
              </option>
            ))}
          </select>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="label">Appointment Date</label>
            <input required type="date" className="input" value={date} onChange={(e) => setDate(e.target.value)} />
          </div>
          <div>
            <label className="label">Preferred Time</label>
            <select className="input" value={time} onChange={(e) => setTime(e.target.value)}>
              {['09:30', '10:00', '11:00', '12:00', '14:00', '15:00', '16:30', '18:00'].map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="label">Consultation Mode</label>
            <select
              className="input"
              value={consultationType}
              onChange={(e) => setConsultationType(e.target.value as 'online' | 'offline')}
            >
              <option value="online">Online (Teleconsult)</option>
              <option value="offline">Offline (In-Person)</option>
            </select>
          </div>
        </div>

        <div>
          <label className="label">Attach Medical Scan / Report (Optional)</label>
          <select className="input" value={selectedScanId} onChange={(e) => setSelectedScanId(e.target.value)}>
            <option value="">No scan attached</option>
            <option value="demo-synthetic-cxr-001">Synthetic Educational Demo Scan (Workflow Example)</option>
            {scans.filter((s) => !s.is_synthetic_example).map((s) => (
              <option key={s.id} value={s.id}>
                {s.detected_modality} — {s.anatomical_region} ({s.original_filename})
              </option>
            ))}
          </select>
          {selectedScanId && (
            <label className="mt-2.5 flex cursor-pointer items-center gap-2 text-xs font-medium text-tealcare-900">
              <input
                type="checkbox"
                checked={consentShare}
                onChange={(e) => setConsentShare(e.target.checked)}
                className="h-4 w-4 rounded border-slate-300 text-tealcare-600"
              />
              I explicitly consent to sharing this original scan and preliminary report with the selected doctor.
            </label>
          )}
        </div>

        <div>
          <label className="label">Reason for Consultation / Symptoms (Optional)</label>
          <textarea
            rows={3}
            className="input"
            placeholder="Share brief context to help the doctor prepare..."
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
          />
        </div>

        <button type="submit" disabled={loading} className="btn-primary w-full py-3">
          <CalendarCheck className="h-4 w-4" /> {loading ? 'Submitting Request...' : 'Submit Appointment Request'}
        </button>
      </form>
    </div>
  );
}
