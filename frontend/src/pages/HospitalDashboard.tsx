import { useEffect, useState } from 'react';
import { Building2, Clock, Users } from 'lucide-react';
import { apiFetch } from '../lib/api';
import { AppointmentStatusBadge, VerifiedDoctorBadge } from '../components/StatusBadge';

interface HospitalDash {
  hospital: {
    name: string;
    facility_type: string;
    city: string;
    address: string;
    accreditation: string;
    is_verified: boolean;
    available_slots: { day: string; slots: string[] }[];
  };
  doctors: { id: string; full_name: string; specialization: string; qualifications: string; consultation_fee: number; verification_status: string }[];
  referrals: { id: string; appointment_code: string; appointment_date: string; appointment_time: string; consultation_type: string; status: string; has_shared_report: boolean }[];
  stats: { total_doctors: number; verified_doctors: number; total_referrals: number; pending_referrals: number };
}

export function HospitalDashboard() {
  const [data, setData] = useState<HospitalDash | null>(null);

  useEffect(() => {
    apiFetch<HospitalDash>('/api/hospitals/dashboard').then(setData).catch(() => {});
  }, []);

  if (!data) return <div className="py-16 text-center text-slate-500">Loading hospital dashboard...</div>;

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <span className="text-xs font-bold uppercase tracking-widest text-indigo-600">{data.hospital.facility_type} Portal</span>
          <h1 className="mt-1 flex items-center gap-2 text-3xl font-extrabold text-slate-900">
            <Building2 className="h-7 w-7 text-brand-600" /> {data.hospital.name}
          </h1>
          <p className="text-sm text-slate-500">{data.hospital.address || data.hospital.city}</p>
        </div>
        <span className={`badge ${data.hospital.is_verified ? 'bg-tealcare-50 text-tealcare-800 border border-tealcare-200' : 'bg-amber-50 text-amber-800 border border-amber-200'}`}>
          {data.hospital.is_verified ? 'Verified Facility' : 'Pending Verification'}
        </span>
      </div>

      <div className="mt-6 grid gap-4 sm:grid-cols-4">
        {[
          { label: 'Affiliated Doctors', val: data.stats.total_doctors },
          { label: 'Verified Doctors', val: data.stats.verified_doctors },
          { label: 'Total Referrals', val: data.stats.total_referrals },
          { label: 'Pending Referrals', val: data.stats.pending_referrals },
        ].map((s) => (
          <div key={s.label} className="card p-5">
            <div className="text-xs font-semibold uppercase text-slate-500">{s.label}</div>
            <div className="mt-2 text-3xl font-extrabold text-brand-700">{s.val}</div>
          </div>
        ))}
      </div>

      <div className="mt-8 grid gap-6 lg:grid-cols-2">
        <div className="card p-6">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <Users className="h-5 w-5 text-brand-600" /> Affiliated Doctors
          </h2>
          <div className="mt-4 space-y-3">
            {data.doctors.map((d) => (
              <div key={d.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3.5 text-sm">
                <div>
                  <div className="font-bold text-slate-900">{d.full_name}</div>
                  <div className="text-xs text-slate-500">{d.specialization} • ₹{d.consultation_fee}</div>
                </div>
                <VerifiedDoctorBadge status={d.verification_status} />
              </div>
            ))}
          </div>
        </div>

        <div className="card p-6">
          <h2 className="flex items-center gap-2 text-lg font-bold text-slate-900">
            <Clock className="h-5 w-5 text-tealcare-600" /> Incoming Referrals
          </h2>
          <div className="mt-4 space-y-3">
            {data.referrals.map((r) => (
              <div key={r.id} className="flex items-center justify-between rounded-xl border border-slate-200 p-3.5 text-sm">
                <div>
                  <div className="font-mono text-xs font-bold text-brand-700">{r.appointment_code}</div>
                  <div className="text-xs text-slate-600">{r.appointment_date} at {r.appointment_time} • {r.consultation_type}</div>
                </div>
                <AppointmentStatusBadge status={r.status} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
